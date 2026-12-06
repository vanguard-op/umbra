"""The admitted tool catalog and the gate every tool call passes.

The catalog lists the action tools the Shadow Runtime may propose, each with its
schema version, policy category, connector service, and handler (FEAT-005,
FEAT-006). A tool call is admitted only when it names a catalog tool with the
matching schema version and its arguments match that version's JSON Schema.
Unknown tools, unknown schema versions, and unknown argument fields are rejected;
the runtime never executes an action.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from shadow_runtime.errors import ConfigurationError
from shadow_runtime.models.entities import ActionCategory
from shadow_runtime.tools.errors import (
    ToolCallRejected,
    ToolRejection,
    ToolSchemaError,
)
from shadow_runtime.tools.handlers import HANDLERS, ToolProposal
from shadow_runtime.tools.schema import validate_arguments

SCHEMAS_ROOT = Path(__file__).resolve().parent / "schemas"

# The Connector Service is the one outbound action boundary the catalog names;
# a tool may not point anywhere else (FEAT-006, architecture.md).
CONNECTOR_SERVICES = frozenset({"connectors"})

# One admitted tool per Action class. The policy category is the PolicyRule
# vocabulary, which differs from the Action class it covers.
ACTION_TOOLS: dict[ActionCategory, str] = {
    "messaging": "email.send_message",
    "scheduling": "calendar.book_event",
    "purchase": "purchase.charge",
    "data_share": "data.share",
}

_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)?$")


class ToolEntry(BaseModel):
    """One admitted tool in the catalog."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64, pattern=_TOOL_NAME.pattern)
    schemaVersion: str = Field(min_length=1, max_length=32)
    policyCategory: Literal["messaging", "scheduling", "purchases", "data_sharing"]
    connectorService: str = Field(min_length=1, max_length=64)
    handler: str = Field(min_length=1, max_length=64)


class ToolCatalog(BaseModel):
    """The admitted tool catalog with a schema version for the turn stamps."""

    model_config = ConfigDict(extra="forbid")

    schemaVersion: str = Field(min_length=1, max_length=32)
    tools: list[ToolEntry]

    @model_validator(mode="after")
    def _names_are_unique(self) -> ToolCatalog:
        names = [entry.name for entry in self.tools]
        if len(names) != len(set(names)):
            raise ValueError("a tool name may appear only once in the catalog")
        return self

    def entry(self, name: str) -> ToolEntry:
        """Return one admitted tool; an unknown name is rejected."""
        for entry in self.tools:
            if entry.name == name:
                return entry
        raise ToolCallRejected(ToolRejection.UNKNOWN_TOOL, name)


class ToolCall(BaseModel):
    """One tool call a planning draft asks the runtime to admit."""

    model_config = ConfigDict(extra="forbid")

    tool: str = Field(min_length=1, max_length=64)
    schemaVersion: str = Field(min_length=1, max_length=32)
    arguments: dict[str, Any]


@dataclass(frozen=True)
class AdmittedTool:
    """A catalog entry with the schema loaded for its version."""

    entry: ToolEntry
    schema: Mapping[str, Any]


class ToolDispatcher:
    """Validate the catalog at startup and gate every call against it."""

    def __init__(
        self, catalog: ToolCatalog, *, schemas_root: Path | None = None
    ) -> None:
        self.catalog = catalog
        self.schemas_root = schemas_root or SCHEMAS_ROOT
        self._tools: dict[str, AdmittedTool] = {}
        for entry in catalog.tools:
            self._tools[entry.name] = AdmittedTool(
                entry=entry, schema=self._load_schema(entry)
            )

    def call_for_action(
        self,
        *,
        category: ActionCategory,
        target_service: str,
        description: str,
        risk_level: str,
        reversible: bool,
        cost_cents: int,
        parameters: Mapping[str, Any],
    ) -> ToolCall:
        """Shape a planning draft into the catalog call for its Action class."""
        entry = self.catalog.entry(ACTION_TOOLS[category])
        return ToolCall(
            tool=entry.name,
            schemaVersion=entry.schemaVersion,
            arguments={
                "targetService": target_service,
                "description": description,
                "riskLevel": risk_level,
                "reversible": reversible,
                "costCents": cost_cents,
                "parameters": dict(parameters),
            },
        )

    def admit(self, call: ToolCall) -> AdmittedTool:
        """Return the admitted tool or reject the call."""
        tool = self._tools.get(call.tool)
        if tool is None:
            raise ToolCallRejected(ToolRejection.UNKNOWN_TOOL, call.tool)
        if tool.entry.schemaVersion != call.schemaVersion:
            raise ToolCallRejected(ToolRejection.SCHEMA_VERSION_MISMATCH, call.tool)
        return tool

    def dispatch(self, call: ToolCall) -> ToolProposal:
        """Admit one call, validate its arguments, and run its handler."""
        tool = self.admit(call)
        try:
            validate_arguments(tool.schema, call.arguments)
        except ToolSchemaError as exc:
            raise ToolCallRejected(ToolRejection.INVALID_ARGUMENTS, call.tool) from exc
        try:
            return HANDLERS[tool.entry.handler](call.arguments)
        except ValidationError as exc:
            # The JSON Schema and the typed parameter model describe one shape;
            # a payload the model rejects is still one invalid call, never a 500.
            raise ToolCallRejected(ToolRejection.INVALID_ARGUMENTS, call.tool) from exc

    def _load_schema(self, entry: ToolEntry) -> Mapping[str, Any]:
        """Load and shape-check the tool's schema for its catalog version."""
        if entry.connectorService not in CONNECTOR_SERVICES:
            raise ConfigurationError(f"Tool {entry.name} names an unknown connector service.")
        if entry.handler not in HANDLERS:
            raise ConfigurationError(f"Tool {entry.name} names an unknown handler.")

        root = self.schemas_root.resolve()
        path = (root / entry.name / f"{entry.schemaVersion}.json").resolve()
        if root not in path.parents:
            raise ConfigurationError(f"Tool {entry.name} has an unsafe schema path.")
        try:
            schema = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ConfigurationError(f"Tool {entry.name} is missing its schema.") from exc
        if not isinstance(schema, dict):
            raise ConfigurationError(f"Tool {entry.name} has a malformed schema.")
        if schema.get("type") != "object" or schema.get("additionalProperties") is not False:
            raise ConfigurationError(f"Tool {entry.name} must be a closed object schema.")
        return schema


def load_tool_catalog(path: Path) -> ToolCatalog:
    """Read the tool catalog and reject an undeclared shape."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return ToolCatalog.model_validate(raw)
    except (OSError, ValueError, ValidationError) as exc:
        raise ConfigurationError("The tool catalog is missing or malformed.") from exc
