"""The orchestration catalog contract (FEAT-004, C-003 revision 10).

The five orchestration tools are declared with their scope and gate: the
owner-shadow harness executes only the session search and the thread read;
dispatch waits for the owner's confirmation and the Conversation Service creates
and sends; cancel and escalate never send on the owner's behalf.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from shadow_runtime.errors import ConfigurationError
from shadow_runtime.tools import (
    ORCHESTRATION_TOOLS,
    OrchestrationCatalog,
    load_orchestration_catalog,
)

SERVICE_ROOT = Path(__file__).resolve().parents[2]
SRC = SERVICE_ROOT / "src" / "shadow_runtime"
CATALOG_PATH = SRC / "tools" / "orchestration.json"


def test_catalog_declares_the_five_orchestration_tools():
    catalog = load_orchestration_catalog(CATALOG_PATH)

    assert catalog.schemaVersion == "v2"
    assert {entry.name for entry in catalog.tools} == set(ORCHESTRATION_TOOLS)
    assert ORCHESTRATION_TOOLS == (
        "search_session_messages",
        "read_thread_status",
        "dispatch_subagent",
        "cancel_subagent",
        "escalate",
    )


def test_each_tool_carries_its_scope_and_gate():
    catalog = load_orchestration_catalog(CATALOG_PATH)
    gates = {
        entry.name: (
            entry.scope,
            entry.requiresOwnerConfirmation,
            entry.sendsMessage,
            entry.executesInTurn,
        )
        for entry in catalog.tools
    }

    assert gates == {
        "search_session_messages": ("session", False, False, True),
        "read_thread_status": ("thread", False, False, True),
        "dispatch_subagent": ("thread", True, True, False),
        "cancel_subagent": ("thread", False, False, False),
        "escalate": ("owner", False, False, False),
    }
    assert all(entry.targetService == "conversation" for entry in catalog.tools)
    assert {entry.name for entry in catalog.executable()} == {
        "search_session_messages",
        "read_thread_status",
    }


def test_every_orchestration_tool_has_a_closed_schema_file():
    catalog = load_orchestration_catalog(CATALOG_PATH)

    for entry in catalog.tools:
        path = (
            SRC
            / "tools"
            / "schemas"
            / "orchestration"
            / entry.name
            / f"{entry.schemaVersion}.json"
        )
        assert path.is_file(), entry.name
        schema = json.loads(path.read_text(encoding="utf-8"))
        assert schema["type"] == "object"
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) == set(schema["properties"])


def test_a_catalog_that_drops_a_tool_is_refused():
    payload = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    payload["tools"] = payload["tools"][:-1]

    with pytest.raises(ValueError):
        OrchestrationCatalog.model_validate(payload)


def test_dispatch_without_owner_confirmation_is_refused():
    payload = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    for entry in payload["tools"]:
        if entry["name"] == "dispatch_subagent":
            entry["requiresOwnerConfirmation"] = False

    with pytest.raises(ValueError):
        OrchestrationCatalog.model_validate(payload)


def test_a_write_tool_cannot_execute_inside_a_turn():
    payload = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    for entry in payload["tools"]:
        if entry["name"] == "dispatch_subagent":
            entry["executesInTurn"] = True

    with pytest.raises(ValueError):
        OrchestrationCatalog.model_validate(payload)


def test_an_unknown_tool_is_not_declared():
    catalog = load_orchestration_catalog(CATALOG_PATH)

    with pytest.raises(ConfigurationError):
        catalog.entry("thread.delete")


def test_a_missing_schema_is_a_configuration_error(tmp_path, monkeypatch):
    import shadow_runtime.tools.orchestration as orchestration

    monkeypatch.setattr(orchestration, "ORCHESTRATION_SCHEMAS_ROOT", tmp_path)

    with pytest.raises(ConfigurationError):
        load_orchestration_catalog(CATALOG_PATH)
