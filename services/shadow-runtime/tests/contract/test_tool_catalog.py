"""Tool catalog contract: admitted tools, schemas, and rejected calls (C-003)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from shadow_runtime.errors import ConfigurationError
from shadow_runtime.models.entities import ActionCategory
from shadow_runtime.tools import (
    ACTION_TOOLS,
    ToolCall,
    ToolCallRejected,
    ToolCatalog,
    ToolDispatcher,
    ToolEntry,
    ToolRejection,
    load_tool_catalog,
)

SERVICE_ROOT = Path(__file__).resolve().parents[2]
SRC = SERVICE_ROOT / "src" / "shadow_runtime"
CATALOG_PATH = SRC / "tools" / "catalog.json"

_ARGUMENTS = {
    "targetService": "calendar",
    "description": "Book Tuesday at 10.",
    "riskLevel": "low",
    "reversible": True,
    "costCents": 0,
    "parameters": {
        "title": "Coffee",
        "startsAt": "2026-12-09T10:00:00Z",
        "endsAt": "2026-12-09T10:30:00Z",
        "participants": ["sam@example.com"],
    },
}

_PURCHASE_ARGUMENTS = {
    "targetService": "stripe",
    "description": "Buy two concert tickets.",
    "riskLevel": "high",
    "reversible": True,
    "costCents": 6500,
    "parameters": {
        "merchant": "Ticketmaster",
        "amountCents": 6500,
        "currency": "USD",
    },
}


@pytest.fixture
def catalog() -> ToolCatalog:
    return load_tool_catalog(CATALOG_PATH)


@pytest.fixture
def dispatcher(catalog) -> ToolDispatcher:
    return ToolDispatcher(catalog)


def test_every_catalog_entry_has_a_schema_file_and_a_known_handler(catalog, dispatcher):
    assert catalog.schemaVersion == "v3"
    for entry in catalog.tools:
        admitted = dispatcher.admit(
            ToolCall(tool=entry.name, schemaVersion=entry.schemaVersion, arguments={})
        )
        assert admitted.entry.policyCategory in {
            "messaging",
            "scheduling",
            "purchases",
            "data_sharing",
        }
        assert admitted.entry.connectorService == "connectors"
        schema_path = SRC / "tools" / "schemas" / entry.name / f"{entry.schemaVersion}.json"
        assert schema_path.is_file()
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        assert schema["type"] == "object"
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) == set(schema["properties"])


def test_every_action_class_maps_to_an_admitted_tool(catalog):
    names = {entry.name for entry in catalog.tools}
    assert set(ACTION_TOOLS) == set(ActionCategory.__args__)
    assert set(ACTION_TOOLS.values()) <= names


def test_an_unknown_tool_is_rejected(dispatcher):
    with pytest.raises(ToolCallRejected) as failure:
        dispatcher.admit(
            ToolCall(tool="calendar.delete_event", schemaVersion="v1", arguments={})
        )
    assert failure.value.reason is ToolRejection.UNKNOWN_TOOL


def test_a_schema_version_mismatch_is_rejected(dispatcher):
    with pytest.raises(ToolCallRejected) as failure:
        dispatcher.admit(
            ToolCall(tool="calendar.book_event", schemaVersion="v1", arguments={})
        )
    assert failure.value.reason is ToolRejection.SCHEMA_VERSION_MISMATCH


def test_an_admitted_call_runs_its_handler(dispatcher):
    proposal = dispatcher.dispatch(
        ToolCall(
            tool="calendar.book_event", schemaVersion="v3", arguments=_ARGUMENTS
        )
    )

    assert proposal.category == "scheduling"
    assert proposal.targetService == "calendar"
    assert proposal.description == "Book Tuesday at 10."
    assert proposal.reversible is True
    assert proposal.parameters.title == "Coffee"
    assert proposal.parameters.participants == ["sam@example.com"]


def test_an_unknown_argument_field_is_rejected(dispatcher):
    arguments = {**_ARGUMENTS, "calendarId": "cal_1"}

    with pytest.raises(ToolCallRejected) as failure:
        dispatcher.dispatch(
            ToolCall(tool="calendar.book_event", schemaVersion="v3", arguments=arguments)
        )
    assert failure.value.reason is ToolRejection.INVALID_ARGUMENTS


def test_a_missing_required_argument_is_rejected(dispatcher):
    arguments = {"description": "Book Tuesday at 10."}

    with pytest.raises(ToolCallRejected) as failure:
        dispatcher.dispatch(
            ToolCall(tool="calendar.book_event", schemaVersion="v3", arguments=arguments)
        )
    assert failure.value.reason is ToolRejection.INVALID_ARGUMENTS


def test_a_wrong_type_or_enum_is_rejected(dispatcher):
    for arguments in (
        {**_ARGUMENTS, "costCents": "free"},
        {**_ARGUMENTS, "riskLevel": "extreme"},
        {**_ARGUMENTS, "reversible": "yes"},
    ):
        with pytest.raises(ToolCallRejected):
            dispatcher.dispatch(
                ToolCall(
                    tool="calendar.book_event", schemaVersion="v3", arguments=arguments
                )
            )


def test_a_tool_schema_rejects_a_target_service_it_does_not_cover(dispatcher):
    with pytest.raises(ToolCallRejected):
        dispatcher.dispatch(
            ToolCall(
                tool="email.send_message",
                schemaVersion="v3",
                arguments={**_ARGUMENTS, "targetService": "calendar"},
            )
        )


def test_a_purchase_charges_through_stripe_with_merchant_amount_and_currency(dispatcher):
    proposal = dispatcher.dispatch(
        ToolCall(
            tool="purchase.charge",
            schemaVersion="v3",
            arguments=_PURCHASE_ARGUMENTS,
        )
    )

    assert proposal.category == "purchase"
    assert proposal.targetService == "stripe"
    assert proposal.parameters.merchant == "Ticketmaster"
    assert proposal.parameters.amountCents == 6500
    assert proposal.parameters.currency == "USD"
    assert proposal.costCents == 6500


@pytest.mark.parametrize(
    "arguments",
    [
        {
            **_PURCHASE_ARGUMENTS,
            "parameters": {"amountCents": 6500, "currency": "USD"},
        },
        {
            **_PURCHASE_ARGUMENTS,
            "parameters": {"merchant": "Ticketmaster", "currency": "USD"},
        },
        {
            **_PURCHASE_ARGUMENTS,
            "parameters": {"merchant": "Ticketmaster", "amountCents": 0, "currency": "USD"},
            "costCents": 0,
        },
        {**_PURCHASE_ARGUMENTS, "targetService": "none"},
        {
            **_PURCHASE_ARGUMENTS,
            "parameters": {
                "merchant": "Ticketmaster",
                "amountCents": 6500,
                "currency": "usd",
            },
        },
    ],
)
def test_a_purchase_missing_merchant_amount_or_a_valid_target_is_rejected(
    dispatcher, arguments
):
    with pytest.raises(ToolCallRejected) as failure:
        dispatcher.dispatch(
            ToolCall(
                tool="purchase.charge", schemaVersion="v3", arguments=arguments
            )
        )
    assert failure.value.reason is ToolRejection.INVALID_ARGUMENTS


def test_a_tool_call_rejects_an_unknown_field():
    with pytest.raises(ValidationError):
        ToolCall(
            tool="calendar.book_event",
            schemaVersion="v1",
            arguments=_ARGUMENTS,
            policy="allow",
        )


def test_the_catalog_rejects_a_duplicate_tool_name(catalog):
    with pytest.raises(ValidationError):
        ToolCatalog(
            schemaVersion="v1",
            tools=[catalog.tools[0], catalog.tools[0]],
        )


def test_a_tool_entry_rejects_an_unknown_policy_category():
    with pytest.raises(ValidationError):
        ToolEntry(
            name="calendar.book_event",
            schemaVersion="v1",
            policyCategory="calendar",
            connectorService="connectors",
            handler="calendar_book_event",
        )


def test_the_dispatcher_refuses_an_unknown_connector_service(catalog):
    broken = ToolCatalog(
        schemaVersion="v1",
        tools=[
            ToolEntry(
                name="calendar.book_event",
                schemaVersion="v1",
                policyCategory="scheduling",
                connectorService="mailbox",
                handler="calendar_book_event",
            )
        ],
    )

    with pytest.raises(ConfigurationError):
        ToolDispatcher(broken)


def test_the_dispatcher_refuses_an_unknown_handler(catalog):
    broken = ToolCatalog(
        schemaVersion="v1",
        tools=[
            ToolEntry(
                name="calendar.book_event",
                schemaVersion="v1",
                policyCategory="scheduling",
                connectorService="connectors",
                handler="calendar_delete_event",
            )
        ],
    )

    with pytest.raises(ConfigurationError):
        ToolDispatcher(broken)


def test_the_dispatcher_refuses_a_missing_schema(catalog, tmp_path):
    with pytest.raises(ConfigurationError):
        ToolDispatcher(catalog, schemas_root=tmp_path)


def test_a_v3_schema_rejects_an_empty_required_parameter(dispatcher):
    cases = (
        (
            "calendar.book_event",
            {
                **_ARGUMENTS,
                "parameters": {**_ARGUMENTS["parameters"], "title": ""},
            },
        ),
        (
            "email.send_message",
            {
                "targetService": "email",
                "description": "Send a note.",
                "riskLevel": "low",
                "reversible": False,
                "costCents": 0,
                "parameters": {"recipient": "sam", "subject": "note", "body": ""},
            },
        ),
        (
            "purchase.charge",
            {
                **_PURCHASE_ARGUMENTS,
                "parameters": {**_PURCHASE_ARGUMENTS["parameters"], "merchant": ""},
            },
        ),
        (
            "data.share",
            {
                "targetService": "email",
                "description": "Share the notes.",
                "riskLevel": "low",
                "reversible": False,
                "costCents": 0,
                "parameters": {
                    "recipient": "sam",
                    "dataDescription": "notes",
                    "purpose": "",
                },
            },
        ),
    )
    for tool, arguments in cases:
        with pytest.raises(ToolCallRejected) as failure:
            dispatcher.dispatch(
                ToolCall(tool=tool, schemaVersion="v3", arguments=arguments)
            )
        assert failure.value.reason is ToolRejection.INVALID_ARGUMENTS


def test_a_v3_calendar_schema_requires_an_iso_instant(dispatcher):
    arguments = {
        **_ARGUMENTS,
        "parameters": {**_ARGUMENTS["parameters"], "startsAt": "next Tuesday at 10"},
    }

    with pytest.raises(ToolCallRejected):
        dispatcher.dispatch(
            ToolCall(tool="calendar.book_event", schemaVersion="v3", arguments=arguments)
        )


def test_a_v3_calendar_schema_requires_a_named_participant(dispatcher):
    arguments = {
        **_ARGUMENTS,
        "parameters": {**_ARGUMENTS["parameters"], "participants": [""]},
    }

    with pytest.raises(ToolCallRejected):
        dispatcher.dispatch(
            ToolCall(tool="calendar.book_event", schemaVersion="v3", arguments=arguments)
        )
