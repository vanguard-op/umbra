"""C-006 execution guard acceptance (FEAT-006, NFR-035, NFR-040).

Every refusal here happens before a provider call: the suite counts the stub
edge before and after. A repeated idempotency key replays the recorded outcome
and never creates a second external change.
"""

from __future__ import annotations

import json

import pytest

from connector_harness import (
    GMAIL_MESSAGE_ID,
    GMAIL_SEND_SCOPE,
    GOOGLE_ACCESS_TOKEN,
    GOOGLE_EVENT_ID,
    execution_payload,
    redis_get,
    scheduling_parameters,
)

pytestmark = pytest.mark.connector_acceptance

EXECUTIONS = "/internal/v1/executions"
CALENDAR_PATH = "/calendar/v3/calendars/primary/events"


def test_a_missing_scope_is_refused_before_any_provider_call(stack, owners):
    owner_id = owners.new()
    stack.providers.granted_scopes["google"] = (GMAIL_SEND_SCOPE,)
    connection = stack.connect(owner_id)
    before = stack.providers.call_count()

    response = stack.client.post(
        EXECUTIONS,
        json=execution_payload(
            connection,
            owner_id,
            "missing-scope",
            category="scheduling",
            target_service="calendar",
            parameters=scheduling_parameters(),
        ),
    )

    assert response.status_code == 409
    problem = response.json()
    assert problem["code"] == "scope_missing"
    assert "calendar.events" in problem["detail"]
    assert stack.providers.call_count() == before


def test_a_wrong_owner_is_refused_before_any_provider_call(stack, owners):
    owner_id = owners.new()
    other_owner = owners.new()
    connection = stack.connect(owner_id)
    before = stack.providers.call_count()

    response = stack.client.post(
        EXECUTIONS, json=execution_payload(connection, other_owner, "wrong-owner")
    )

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
    assert stack.providers.call_count() == before


def test_repeated_execution_replays_the_recorded_outcome(stack, owners):
    owner_id = owners.new()
    connection = stack.connect(owner_id)
    payload = execution_payload(connection, owner_id, "repeat-messaging")

    first = stack.client.post(EXECUTIONS, json=payload)

    assert first.status_code == 200, first.text
    outcome = first.json()
    assert outcome["status"] == "executed"
    assert outcome["externalReference"] == GMAIL_MESSAGE_ID
    assert outcome["reversible"] is False
    sends = stack.providers.calls_to("gmail.googleapis.com")
    assert len(sends) == 1
    assert sends[0].headers["authorization"] == f"Bearer {GOOGLE_ACCESS_TOKEN}"
    assert GOOGLE_ACCESS_TOKEN not in first.text

    second = stack.client.post(EXECUTIONS, json=payload)

    assert second.status_code == 200, second.text
    assert second.json() == outcome
    assert len(stack.providers.calls_to("gmail.googleapis.com")) == 1
    record = json.loads(
        redis_get("connector:idempotency:execute:repeat-messaging") or "{}"
    )
    assert record["state"] == "complete"
    assert record["outcome"]["status"] == "executed"


def test_repeated_scheduling_execution_creates_one_calendar_event(stack, owners):
    owner_id = owners.new()
    connection = stack.connect(owner_id)
    payload = execution_payload(
        connection,
        owner_id,
        "repeat-scheduling",
        category="scheduling",
        target_service="calendar",
        parameters=scheduling_parameters(),
    )

    first = stack.client.post(EXECUTIONS, json=payload)

    assert first.status_code == 200, first.text
    assert first.json()["status"] == "executed"
    assert first.json()["externalReference"] == GOOGLE_EVENT_ID
    assert first.json()["reversible"] is True
    created = [
        call
        for call in stack.providers.calls_to("www.googleapis.com")
        if call.method == "POST" and call.path == CALENDAR_PATH
    ]
    assert len(created) == 1
    assert created[0].json_body["summary"] == "Dinner with Rae"
    assert created[0].json_body["start"]["dateTime"] == payload["parameters"]["startsAt"]
    assert created[0].json_body["end"]["dateTime"] == payload["parameters"]["endsAt"]

    second = stack.client.post(EXECUTIONS, json=payload)

    assert second.status_code == 200, second.text
    assert second.json() == first.json()
    created_after = [
        call
        for call in stack.providers.calls_to("www.googleapis.com")
        if call.method == "POST" and call.path == CALENDAR_PATH
    ]
    assert len(created_after) == 1


def test_an_execution_without_an_idempotency_key_is_refused(stack, owners):
    owner_id = owners.new()
    connection = stack.connect(owner_id)
    before = stack.providers.call_count()
    payload = execution_payload(connection, owner_id, "key-that-is-removed")
    del payload["idempotencyKey"]

    response = stack.client.post(EXECUTIONS, json=payload)

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"
    assert stack.providers.call_count() == before
