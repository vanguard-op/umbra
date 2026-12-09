"""The orchestration tool catalog (FEAT-004, architecture.md).

The owner's shadow proposes a friend thread and the Conversation Service is the
only creator of threads and sender of messages. This catalog declares the four
orchestration tools the runtime may request, with the guarantee that creating a
thread and sending a shadow message run only after the owner confirms a thread
proposal. The runtime never executes an orchestration tool here: it returns a
thread proposal and the Conversation Service performs the confirmed action
(C-003 revision 9, C-001 revision 21, Flow 12).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from shadow_runtime.errors import ConfigurationError

ORCHESTRATION_SCHEMAS_ROOT = Path(__file__).resolve().parent / "schemas" / "orchestration"

ORCHESTRATION_TOOLS = (
    "thread.create",
    "thread.send_shadow_message",
    "thread.read_status",
    "owner.escalate",
)

_CONFIRMATION_TOOLS = frozenset({"thread.create", "thread.send_shadow_message"})


class OrchestrationTool(BaseModel):
    """One admitted orchestration tool and the gate it carries."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64)
    schemaVersion: str = Field(min_length=1, max_length=32)
    targetService: str = Field(min_length=1, max_length=64)
    requiresOwnerConfirmation: bool
    sendsMessage: bool
    description: str = Field(min_length=1, max_length=300)


class OrchestrationCatalog(BaseModel):
    """The four orchestration tools, each with its version and gate."""

    model_config = ConfigDict(extra="forbid")

    schemaVersion: str = Field(min_length=1, max_length=32)
    tools: list[OrchestrationTool]

    @model_validator(mode="after")
    def _declares_the_catalog(self) -> OrchestrationCatalog:
        """Require exactly the four declared tools with their gates."""
        names = [entry.name for entry in self.tools]
        if len(names) != len(set(names)):
            raise ValueError("an orchestration tool name may appear only once")
        if set(names) != set(ORCHESTRATION_TOOLS):
            raise ValueError("the orchestration catalog must declare its four tools")
        for entry in self.tools:
            if entry.targetService != "conversation":
                raise ValueError("an orchestration tool targets the Conversation Service")
            if entry.name in _CONFIRMATION_TOOLS:
                if not entry.requiresOwnerConfirmation:
                    raise ValueError("creating or sending requires the owner's confirmation")
            elif entry.requiresOwnerConfirmation:
                raise ValueError("only creating and sending require the owner's confirmation")
            if entry.name == "thread.send_shadow_message":
                if not entry.sendsMessage:
                    raise ValueError("sending a shadow message sends a message")
            elif entry.sendsMessage:
                raise ValueError("only sending a shadow message sends a message")
        return self

    def entry(self, name: str) -> OrchestrationTool:
        """Return one declared tool; an unknown name is a configuration error."""
        for entry in self.tools:
            if entry.name == name:
                return entry
        raise ConfigurationError(f"Orchestration tool {name} is not declared.")


def load_orchestration_catalog(path: Path) -> OrchestrationCatalog:
    """Read the orchestration catalog and validate every declared schema."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        catalog = OrchestrationCatalog.model_validate(raw)
    except (OSError, ValueError, ValidationError) as exc:
        raise ConfigurationError("The orchestration catalog is missing or malformed.") from exc

    root = ORCHESTRATION_SCHEMAS_ROOT.resolve()
    for entry in catalog.tools:
        schema_path = (root / entry.name / f"{entry.schemaVersion}.json").resolve()
        if root not in schema_path.parents:
            raise ConfigurationError(f"Orchestration tool {entry.name} has an unsafe path.")
        try:
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ConfigurationError(
                f"Orchestration tool {entry.name} is missing its schema."
            ) from exc
        if not isinstance(schema, Mapping):
            raise ConfigurationError(f"Orchestration tool {entry.name} has a malformed schema.")
        if schema.get("type") != "object" or schema.get("additionalProperties") is not False:
            raise ConfigurationError(
                f"Orchestration tool {entry.name} must be a closed object schema."
            )
    return catalog


__all__ = [
    "ORCHESTRATION_SCHEMAS_ROOT",
    "ORCHESTRATION_TOOLS",
    "OrchestrationCatalog",
    "OrchestrationTool",
    "load_orchestration_catalog",
]