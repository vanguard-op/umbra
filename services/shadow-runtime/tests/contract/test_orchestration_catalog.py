"""The orchestration catalog contract (FEAT-004, architecture.md).

The four orchestration tools are declared with their gates: creating a thread
and sending a shadow message require the owner's confirmation and run through
the Conversation Service; reading status and escalating never send.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from shadow_runtime.errors import ConfigurationError
from shadow_runtime.tools import (
    ORCHESTRATION_TOOLS,
    OrchestrationCatalog,
    OrchestrationTool,
    load_orchestration_catalog,
)

SERVICE_ROOT = Path(__file__).resolve().parents[2]
SRC = SERVICE_ROOT / "src" / "shadow_runtime"
CATALOG_PATH = SRC / "tools" / "orchestration.json"


def test_catalog_declares_the_four_orchestration_tools():
    catalog = load_orchestration_catalog(CATALOG_PATH)

    assert catalog.schemaVersion == "v1"
    assert {entry.name for entry in catalog.tools} == set(ORCHESTRATION_TOOLS)
    assert ORCHESTRATION_TOOLS == (
        "thread.create",
        "thread.send_shadow_message",
        "thread.read_status",
        "owner.escalate",
    )


def test_create_and_send_require_the_owner_and_read_and_escalate_do_not():
    catalog = load_orchestration_catalog(CATALOG_PATH)
    gates = {
        entry.name: (entry.requiresOwnerConfirmation, entry.sendsMessage)
        for entry in catalog.tools
    }

    assert gates == {
        "thread.create": (True, False),
        "thread.send_shadow_message": (True, True),
        "thread.read_status": (False, False),
        "owner.escalate": (False, False),
    }
    assert all(entry.targetService == "conversation" for entry in catalog.tools)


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


def test_create_without_owner_confirmation_is_refused():
    with pytest.raises(ValueError):
        OrchestrationCatalog(
            schemaVersion="v1",
            tools=[
                OrchestrationTool(
                    name="thread.create",
                    schemaVersion="v1",
                    targetService="conversation",
                    requiresOwnerConfirmation=False,
                    sendsMessage=False,
                    description="Open a thread.",
                ),
                *[
                    OrchestrationTool(
                        name=name,
                        schemaVersion="v1",
                        targetService="conversation",
                        requiresOwnerConfirmation=name == "thread.send_shadow_message",
                        sendsMessage=name == "thread.send_shadow_message",
                        description="A declared tool.",
                    )
                    for name in ORCHESTRATION_TOOLS
                    if name != "thread.create"
                ],
            ],
        )


def test_an_unknown_tool_is_not_declared():
    catalog = load_orchestration_catalog(CATALOG_PATH)

    with pytest.raises(ConfigurationError):
        catalog.entry("thread.delete")


def test_a_missing_schema_is_a_configuration_error(tmp_path, monkeypatch):
    import shadow_runtime.tools.orchestration as orchestration

    monkeypatch.setattr(orchestration, "ORCHESTRATION_SCHEMAS_ROOT", tmp_path)

    with pytest.raises(ConfigurationError):
        load_orchestration_catalog(CATALOG_PATH)