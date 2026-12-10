"""The orchestration tool catalog (FEAT-004, C-003 revision 10).

The owner's shadow works as a harness: it classifies the owner's message, searches
the current session, reads a dispatched thread's state, and returns an answer or
one dispatch proposal. This catalog declares the five orchestration tools the
contract records, each with its scope, version, and gate.

The runtime executes only the read tools here. A dispatch runs only after the
owner confirms a pending dispatch, a run is cancelled from the session's Threads
sheet, and a handoff reply notifies the owner, so the Conversation Service
performs every creation and send (C-003 revision 10, C-001 revision 22, Flow 12).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from shadow_runtime.errors import ConfigurationError

ORCHESTRATION_SCHEMAS_ROOT = Path(__file__).resolve().parent / "schemas" / "orchestration"

ORCHESTRATION_TOOLS = (
    "search_session_messages",
    "read_thread_status",
    "dispatch_subagent",
    "cancel_subagent",
    "escalate",
)

_TOOL_SCOPE: dict[str, str] = {
    "search_session_messages": "session",
    "read_thread_status": "thread",
    "dispatch_subagent": "thread",
    "cancel_subagent": "thread",
    "escalate": "owner",
}

# A turn may search its session and read a thread's state. Dispatch waits for the
# owner, cancel runs from the Threads sheet, and escalate is the handoff result.
_EXECUTABLE_IN_TURN = frozenset({"search_session_messages", "read_thread_status"})


class OrchestrationTool(BaseModel):
    """One admitted orchestration tool and the gate it carries."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64)
    schemaVersion: str = Field(min_length=1, max_length=32)
    scope: Literal["session", "thread", "owner"]
    targetService: str = Field(min_length=1, max_length=64)
    requiresOwnerConfirmation: bool
    sendsMessage: bool
    executesInTurn: bool
    description: str = Field(min_length=1, max_length=400)


class OrchestrationCatalog(BaseModel):
    """The five orchestration tools, each with its scope, version, and gate."""

    model_config = ConfigDict(extra="forbid")

    schemaVersion: str = Field(min_length=1, max_length=32)
    tools: list[OrchestrationTool]

    @model_validator(mode="after")
    def _declares_the_catalog(self) -> OrchestrationCatalog:
        """Require exactly the five declared tools with their scopes and gates."""
        names = [entry.name for entry in self.tools]
        if len(names) != len(set(names)):
            raise ValueError("an orchestration tool name may appear only once")
        if set(names) != set(ORCHESTRATION_TOOLS):
            raise ValueError("the orchestration catalog must declare its five tools")
        for entry in self.tools:
            if entry.targetService != "conversation":
                raise ValueError("an orchestration tool targets the Conversation Service")
            if entry.scope != _TOOL_SCOPE[entry.name]:
                raise ValueError("an orchestration tool carries its declared scope")
            if entry.name == "dispatch_subagent":
                if not entry.requiresOwnerConfirmation:
                    raise ValueError("dispatching requires the owner's confirmation")
                if not entry.sendsMessage:
                    raise ValueError("a dispatch sends the brief as the thread's first message")
            elif entry.requiresOwnerConfirmation:
                raise ValueError("only dispatching requires the owner's confirmation")
            if entry.name != "dispatch_subagent" and entry.sendsMessage:
                raise ValueError("only a dispatch sends a message")
            if entry.executesInTurn != (entry.name in _EXECUTABLE_IN_TURN):
                raise ValueError("only the read tools execute inside a turn")
        return self

    def entry(self, name: str) -> OrchestrationTool:
        """Return one declared tool; an unknown name is a configuration error."""
        for entry in self.tools:
            if entry.name == name:
                return entry
        raise ConfigurationError(f"Orchestration tool {name} is not declared.")

    def executable(self) -> tuple[OrchestrationTool, ...]:
        """Return the tools a turn may execute, in catalog order."""
        return tuple(entry for entry in self.tools if entry.executesInTurn)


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
