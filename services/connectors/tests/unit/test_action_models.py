"""Category parameter validation and C-006 wire shapes for execution (C-006)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.actions.errors import ExecutionRefusal
from app.actions.models import (
    AuthenticationHandoff,
    ExecutionRequest,
    ExecutionResult,
    UndoRequest,
    validate_category_target,
)

BASE = {
    "actionId": "action-1",
    "ownerUserId": "owner-1",
    "connectionId": "connection-1",
    "category": "messaging",
    "targetService": "email",
    "parameters": {"recipient": "friend@example.com", "subject": "Hello", "body": "Body"},
    "idempotencyKey": "key-1",
}


def _request(**overrides) -> ExecutionRequest:
    payload = dict(BASE)
    payload.update(overrides)
    return ExecutionRequest(**payload)


def test_the_request_reads_the_contract_aliases():
    request = _request()

    assert request.action_id == "action-1"
    dumped = request.model_dump(by_alias=True)
    assert dumped["actionId"] == "action-1"
    assert dumped["targetService"] == "email"


def test_an_unknown_field_is_rejected():
    with pytest.raises(ValidationError):
        _request(extra="value")


def test_messaging_parameters_validate():
    _request().validated_parameters()


def test_a_missing_parameter_is_a_typed_422():
    with pytest.raises(ExecutionRefusal) as raised:
        _request(
            parameters={"recipient": "friend@example.com", "subject": "Hello"}
        ).validated_parameters()

    assert raised.value.status == 422
    assert raised.value.code == "invalid_parameters"


def test_an_extra_parameter_is_a_typed_422():
    with pytest.raises(ExecutionRefusal) as raised:
        _request(
            parameters={
                "recipient": "friend@example.com",
                "subject": "Hello",
                "body": "Body",
                "cc": "other@example.com",
            }
        ).validated_parameters()

    assert raised.value.code == "invalid_parameters"


def test_purchase_parameters_validate():
    _request(
        category="purchase",
        targetService="stripe",
        parameters={"merchant": "Cafe", "amountCents": 1250, "currency": "USD"},
    ).validated_parameters()


def test_a_currency_outside_iso_4217_is_rejected():
    with pytest.raises(ExecutionRefusal):
        _request(
            category="purchase",
            targetService="stripe",
            parameters={"merchant": "Cafe", "amountCents": 1250, "currency": "usd"},
        ).validated_parameters()


def test_a_purchase_must_target_stripe():
    with pytest.raises(ExecutionRefusal) as raised:
        _request(
            category="purchase",
            targetService="email",
            parameters={"merchant": "Cafe", "amountCents": 1250, "currency": "USD"},
        ).validated_parameters()

    assert raised.value.code == "invalid_parameters"


def test_scheduling_parameters_require_an_end_after_the_start():
    with pytest.raises(ExecutionRefusal):
        _request(
            category="scheduling",
            targetService="calendar",
            parameters={
                "title": "Coffee",
                "startsAt": "2027-01-01T11:00:00Z",
                "endsAt": "2027-01-01T10:00:00Z",
                "participants": ["friend@example.com"],
            },
        ).validated_parameters()


def test_data_share_parameters_validate():
    _request(
        category="data_share",
        targetService="email",
        parameters={
            "recipient": "friend@example.com",
            "dataDescription": "My address",
            "purpose": "Delivery",
        },
    ).validated_parameters()


def test_validate_category_target_rejects_a_mismatch():
    with pytest.raises(ExecutionRefusal):
        validate_category_target("scheduling", "email")
    validate_category_target("scheduling", "calendar")


def test_a_failed_result_carries_its_code_and_reason():
    with pytest.raises(ValidationError):
        ExecutionResult(status="failed", reversible=False)

    result = ExecutionResult(
        status="failed",
        reversible=False,
        failureCode="declined",
        failureReason="The issuer declined the card.",
    )
    assert result.failure_code == "declined"


def test_an_authenticating_result_carries_its_handoff():
    with pytest.raises(ValidationError):
        ExecutionResult(status="authenticating", reversible=False)

    handoff = AuthenticationHandoff(
        authenticationUrl="https://pay.example/step",
        expiresAt=datetime.now(UTC),
    )
    result = ExecutionResult(
        status="authenticating",
        externalReference="pi_1",
        reversible=False,
        authentication=handoff,
    )
    assert result.authentication is handoff


def test_undo_request_requires_an_external_reference():
    with pytest.raises(ValidationError):
        UndoRequest(
            connectionId="connection-1",
            category="purchase",
            targetService="stripe",
            externalReference="",
            idempotencyKey="undo-key",
        )