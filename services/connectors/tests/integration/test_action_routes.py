"""Execution and undo routes through FastAPI's test client (C-006).

No test calls a live provider: the adapters are stubs over the harness registry
and the vault, Redis, and database are doubles.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from conftest import StubAdapter, connection_record

from app.actions.executor import ActionExecutor
from app.providers.base import (
    CapabilitySpec,
    ProviderExecution,
    ProviderUndo,
    TokenBundle,
)

STRIPE_CAPABILITIES = {
    "read_payment_method": CapabilitySpec(
        category="read_payment_method", scopes=("stripe.payment_method.read",)
    ),
    "purchase": CapabilitySpec(category="purchase", scopes=("stripe.charge",)),
    "refund": CapabilitySpec(category="refund", scopes=("stripe.refund",)),
}

MESSAGING = {"recipient": "friend@example.com", "subject": "Coffee", "body": "Ten?"}

EXECUTION = {
    "actionId": "action-1",
    "ownerUserId": "owner-1",
    "connectionId": "connection-1",
    "category": "messaging",
    "targetService": "email",
    "parameters": MESSAGING,
    "idempotencyKey": "key-1",
}

UNDO = {
    "connectionId": "connection-1",
    "category": "purchase",
    "targetService": "stripe",
    "externalReference": "pi_123",
    "idempotencyKey": "undo-key",
}


class CountingAdapter(StubAdapter):
    """Adapter double that counts the provider calls it receives."""

    def __init__(self, *, provider: str = "google", capabilities=None) -> None:
        super().__init__(provider=provider)
        if capabilities is not None:
            self.capabilities = capabilities
        self.calls = 0

    async def execute(self, **kwargs: Any) -> ProviderExecution:
        self.calls += 1
        return ProviderExecution(
            status="executed", external_reference="external-1", reversible=True
        )

    async def undo(self, **kwargs: Any) -> ProviderUndo:
        return ProviderUndo(status="undone", undo_reference="undo-1")


def seed(harness, record=None, token: TokenBundle | None = None):
    record = record or connection_record()
    harness.connections.records[record.id] = record
    if record.token_ref:
        harness.vault.secrets[record.token_ref] = token or TokenBundle(
            access_token="access-token",
            refresh_token=None,
            expires_at=datetime.now(UTC),
            scopes=("mail.send",),
        )
    return record


def recording(harness, provider: str = "google", capabilities=None) -> CountingAdapter:
    adapter = CountingAdapter(provider=provider, capabilities=capabilities)
    harness.adapters[provider] = adapter
    return adapter


@pytest.fixture
def action_harness(harness):
    """Point the app's mounted execution routes at the harness executor."""
    harness.client.app.state.action_executor = ActionExecutor(
        connections=harness.connections,
        vault=harness.vault,
        registry=harness.registry,
        redis=harness.redis,
    )
    return harness


def test_execute_returns_the_typed_outcome_and_hides_tokens(action_harness):
    adapter = recording(action_harness)
    seed(action_harness, connection_record(scopes="mail.send"))

    response = action_harness.client.post(
        "/internal/v1/executions", json=EXECUTION
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "executed"
    assert body["reversible"] is True
    assert body["externalReference"] == "external-1"
    assert "access-token" not in response.text
    assert adapter.calls == 1


def test_a_repeated_execution_replays_without_a_second_call(action_harness):
    adapter = recording(action_harness)
    seed(action_harness, connection_record(scopes="mail.send"))

    first = action_harness.client.post("/internal/v1/executions", json=EXECUTION)
    second = action_harness.client.post("/internal/v1/executions", json=EXECUTION)

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert adapter.calls == 1


def test_a_missing_scope_is_a_problem_with_a_correlation_id(action_harness):
    adapter = recording(action_harness)
    seed(action_harness, connection_record(scopes="calendar.write"))

    response = action_harness.client.post(
        "/internal/v1/executions", json=EXECUTION
    )

    assert response.status_code == 409
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "scope_missing"
    assert body["correlationId"]
    assert "mail.send" in body["detail"]
    assert adapter.calls == 0


def test_a_concurrent_duplicate_asks_the_caller_to_retry(action_harness):
    adapter = recording(action_harness)
    seed(action_harness, connection_record(scopes="mail.send"))
    action_harness.redis.values["connector:idempotency:execute:key-1"] = (
        '{"state":"in_progress"}'
    )

    response = action_harness.client.post(
        "/internal/v1/executions", json=EXECUTION
    )

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "1"
    assert response.json()["code"] == "rate_limited"
    assert adapter.calls == 0


def test_a_malformed_execution_is_a_typed_problem(action_harness):
    seed(action_harness, connection_record(scopes="mail.send"))
    payload = dict(EXECUTION)
    payload.pop("idempotencyKey")

    response = action_harness.client.post(
        "/internal/v1/executions", json=payload
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_a_revoked_grant_is_refused_over_http(action_harness):
    recording(action_harness)
    seed(action_harness, connection_record(status="revoked"))

    response = action_harness.client.post(
        "/internal/v1/executions", json=EXECUTION
    )

    assert response.status_code == 409
    assert response.json()["code"] == "grant_revoked"


def test_undo_returns_the_reversal(action_harness):
    adapter = recording(
        action_harness, provider="stripe", capabilities=STRIPE_CAPABILITIES
    )
    seed(
        action_harness,
        connection_record(
            provider="stripe",
            scopes="stripe.payment_method.read stripe.charge stripe.refund",
        ),
    )

    response = action_harness.client.post(
        "/internal/v1/executions/action-2/undo", json=UNDO
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "undone"
    assert response.json()["undoReference"] == "undo-1"
    assert adapter.calls == 0


def test_authentication_returns_the_hosted_step(action_harness):
    seed(
        action_harness,
        connection_record(
            provider="stripe",
            scopes="stripe.payment_method.read stripe.charge stripe.refund",
        ),
    )
    adapter = recording(
        action_harness, provider="stripe", capabilities=STRIPE_CAPABILITIES
    )

    response = action_harness.client.post(
        "/internal/v1/executions/action-2/authentication",
        json={"connectionId": "connection-1", "externalReference": "pi_123"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["authenticationUrl"].startswith("https://")
    assert response.json()["expiresAt"]
    assert adapter.calls == 0


def test_the_mounted_app_composes_its_own_executor(action_harness):
    recording(action_harness)
    seed(action_harness, connection_record(scopes="mail.send"))
    del action_harness.client.app.state.action_executor

    response = action_harness.client.post(
        "/internal/v1/executions", json=EXECUTION
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "executed"
    assert action_harness.client.app.state.action_executor is not None


def test_openapi_exposes_the_execution_paths(action_harness):
    response = action_harness.client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/internal/v1/executions" in paths
    assert "/internal/v1/executions/{actionId}/undo" in paths
    assert "/internal/v1/executions/{actionId}/authentication" in paths
    assert (
        paths["/internal/v1/executions"]["post"]["operationId"] == "executeAction"
    )