"""Execution checks, reservations, retries, undo, and revocation (C-006).

No test calls a live provider: the adapters are stubs over the harness registry
and the vault, Redis, and database are doubles.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, ClassVar

import pytest
from conftest import FakeVault, StubAdapter, connection_record

from app.actions.errors import ExecutionRefusal
from app.actions.executor import ActionExecutor
from app.actions.models import AuthenticationRequest, ExecutionRequest, UndoRequest
from app.db.repository import now
from app.providers.base import (
    CapabilitySpec,
    ProviderCallError,
    ProviderExecution,
    ProviderUndo,
    TokenBundle,
)
from app.vault.client import VaultError

STRIPE_CAPABILITIES: dict[str, CapabilitySpec] = {
    "read_payment_method": CapabilitySpec(
        category="read_payment_method", scopes=("stripe.payment_method.read",)
    ),
    "purchase": CapabilitySpec(category="purchase", scopes=("stripe.charge",)),
    "refund": CapabilitySpec(category="refund", scopes=("stripe.refund",)),
}

MESSAGING = {
    "recipient": "friend@example.com",
    "subject": "Coffee",
    "body": "See you at ten.",
}
PURCHASE = {"merchant": "Cafe", "amountCents": 1250, "currency": "USD"}


class Sleeps:
    """Records the delays the executor waits between retries."""

    def __init__(self) -> None:
        self.delays: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.delays.append(seconds)


class RecordingAdapter(StubAdapter):
    """Stub adapter that records every call and replays queued failures."""

    capabilities: ClassVar[dict[str, CapabilitySpec]] = StubAdapter.capabilities

    def __init__(
        self,
        *,
        provider: str = "google",
        capabilities: dict[str, CapabilitySpec] | None = None,
        token: TokenBundle | None = None,
    ) -> None:
        super().__init__(provider=provider, token=token)
        if capabilities is not None:
            self.capabilities = capabilities
        self.executions: list[dict[str, Any]] = []
        self.undos: list[dict[str, Any]] = []
        self.handoffs: list[dict[str, Any]] = []
        self.execute_errors: list[Exception] = []
        self.undo_errors: list[Exception] = []
        self.execute_result = ProviderExecution(
            status="executed", external_reference="external-1", reversible=True
        )
        self.undo_result = ProviderUndo(status="undone", undo_reference="undo-1")
        self.handoff_result = ProviderExecution(
            status="authenticating",
            external_reference="pi_1",
            authentication_url="https://pay.example/step",
            authentication_expires_at=datetime.now(UTC),
        )
        self.on_execute = None

    async def execute(
        self,
        *,
        category: str,
        parameters: dict[str, Any],
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderExecution:
        self.executions.append(
            {
                "category": category,
                "parameters": parameters,
                "access_token": access_token,
                "idempotency_key": idempotency_key,
            }
        )
        if self.on_execute is not None:
            self.on_execute()
        if self.execute_errors:
            raise self.execute_errors.pop(0)
        return self.execute_result

    async def undo(
        self,
        *,
        category: str,
        external_reference: str,
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderUndo:
        self.undos.append(
            {
                "category": category,
                "external_reference": external_reference,
                "access_token": access_token,
                "idempotency_key": idempotency_key,
            }
        )
        if self.undo_errors:
            raise self.undo_errors.pop(0)
        return self.undo_result

    async def authentication_handoff(
        self, *, external_reference: str, access_token: str
    ) -> ProviderExecution:
        self.handoffs.append(
            {"external_reference": external_reference, "access_token": access_token}
        )
        return self.handoff_result


class RevokingVault(FakeVault):
    """Vault double that revokes the grant while the token is being loaded."""

    def __init__(self, store, connection_id: str) -> None:
        super().__init__()
        self._store = store
        self._connection_id = connection_id

    async def load(self, reference: str) -> TokenBundle:
        await self._store.set_status(
            self._connection_id,
            status="revoked",
            revoked_at=now(),
            clear_token_ref=True,
        )
        return await super().load(reference)


class BlindVault(FakeVault):
    """Vault double that cannot be reached."""

    async def load(self, reference: str) -> TokenBundle:
        raise VaultError("vault read failed")


class BrokenRedis:
    """Redis double whose reservation write always fails."""

    async def set(self, *args, **kwargs):
        raise ConnectionError("redis is down")

    async def get(self, *args, **kwargs):
        raise ConnectionError("redis is down")

    async def delete(self, *args, **kwargs):
        raise ConnectionError("redis is down")


def _token(access_token: str = "access-token") -> TokenBundle:
    return TokenBundle(
        access_token=access_token,
        refresh_token=None,
        expires_at=datetime.now(UTC),
        scopes=("mail.send",),
    )


def seed(harness, record=None, *, token: TokenBundle | None = None):
    record = record or connection_record()
    harness.connections.records[record.id] = record
    if record.token_ref:
        harness.vault.secrets[record.token_ref] = token or _token()
    return record


def executor(harness, **kwargs) -> ActionExecutor:
    kwargs.setdefault("ttl_seconds", 3_600)
    return ActionExecutor(
        connections=harness.connections,
        vault=harness.vault,
        registry=harness.registry,
        redis=harness.redis,
        **kwargs,
    )


def recording(harness, provider: str = "google", capabilities=None) -> RecordingAdapter:
    adapter = RecordingAdapter(provider=provider, capabilities=capabilities)
    harness.adapters[provider] = adapter
    return adapter


def request(**overrides) -> ExecutionRequest:
    payload = {
        "action_id": "action-1",
        "owner_user_id": "owner-1",
        "connection_id": "connection-1",
        "category": "messaging",
        "target_service": "email",
        "parameters": dict(MESSAGING),
        "idempotency_key": "key-1",
    }
    payload.update(overrides)
    return ExecutionRequest(**payload)


def purchase_request(**overrides) -> ExecutionRequest:
    payload = {
        "action_id": "action-2",
        "owner_user_id": "owner-1",
        "connection_id": "connection-1",
        "category": "purchase",
        "target_service": "stripe",
        "parameters": dict(PURCHASE),
        "idempotency_key": "purchase-key",
    }
    payload.update(overrides)
    return ExecutionRequest(**payload)


def undo_request(**overrides) -> UndoRequest:
    payload = {
        "connection_id": "connection-1",
        "category": "purchase",
        "target_service": "stripe",
        "external_reference": "pi_123",
        "idempotency_key": "undo-key",
    }
    payload.update(overrides)
    return UndoRequest(**payload)


def stripe_connection(**overrides):
    values = {
        "provider": "stripe",
        "scopes": "stripe.payment_method.read stripe.charge stripe.refund",
    }
    values.update(overrides)
    return connection_record(**values)


async def test_execution_calls_the_adapter_once_and_records_the_outcome(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send calendar.write"))

    result = await executor(harness).execute(request())

    assert result.status == "executed"
    assert result.reversible is True
    assert result.external_reference == "external-1"
    assert len(adapter.executions) == 1
    assert adapter.executions[0]["access_token"] == "access-token"
    assert adapter.executions[0]["idempotency_key"] == "key-1"
    assert adapter.executions[0]["parameters"] == MESSAGING
    assert harness.redis.values["connector:idempotency:execute:key-1"]


async def test_a_repeated_key_returns_the_recorded_outcome_without_a_second_call(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    engine = executor(harness)

    first = await engine.execute(request())
    second = await engine.execute(request())

    assert first == second
    assert len(adapter.executions) == 1


async def test_a_concurrent_duplicate_is_told_the_operation_is_in_progress(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    harness.redis.values["connector:idempotency:execute:key-1"] = '{"state":"in_progress"}'

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).execute(request())

    assert raised.value.status == 429
    assert raised.value.code == "rate_limited"
    assert raised.value.headers == {"Retry-After": "1"}
    assert adapter.executions == []


async def test_the_reservation_exists_while_the_provider_call_runs(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    observed: list[str | None] = []
    adapter.on_execute = lambda: observed.append(
        harness.redis.values.get("connector:idempotency:execute:key-1")
    )

    await executor(harness).execute(request())

    assert observed == ['{"state":"in_progress"}']


async def test_redis_unavailability_refuses_before_any_provider_call(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    engine = ActionExecutor(
        connections=harness.connections,
        vault=harness.vault,
        registry=harness.registry,
        redis=BrokenRedis(),
    )

    with pytest.raises(ExecutionRefusal) as raised:
        await engine.execute(request())

    assert raised.value.status == 503
    assert raised.value.code == "dependency_unavailable"
    assert adapter.executions == []


async def test_a_wrong_owner_is_refused_before_the_vault_or_provider(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    loads: list[str] = []

    async def _load(reference: str) -> TokenBundle:
        loads.append(reference)
        return _token()

    harness.vault.load = _load  # type: ignore[method-assign]

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).execute(request(owner_user_id="owner-2"))

    assert raised.value.status == 404
    assert raised.value.code == "not_found"
    assert loads == []
    assert adapter.executions == []


async def test_a_revoked_grant_is_refused(harness):
    adapter = recording(harness)
    seed(harness, connection_record(status="revoked"))

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).execute(request())

    assert raised.value.status == 409
    assert raised.value.code == "grant_revoked"
    assert adapter.executions == []


async def test_an_errored_grant_is_refused_as_inactive(harness):
    seed(harness, connection_record(status="error"))

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).execute(request())

    assert raised.value.status == 409
    assert raised.value.code == "connection_inactive"


async def test_a_missing_scope_is_refused_and_named(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="calendar.write"))

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).execute(request())

    assert raised.value.status == 409
    assert raised.value.code == "scope_missing"
    assert "mail.send" in raised.value.detail
    assert adapter.executions == []


async def test_an_undeclared_capability_is_refused(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send calendar.write"))

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).execute(
            request(
                category="data_share",
                target_service="email",
                parameters={
                    "recipient": "friend@example.com",
                    "dataDescription": "My address",
                    "purpose": "Delivery",
                },
            )
        )

    assert raised.value.status == 422
    assert raised.value.code == "unsupported_action"
    assert adapter.executions == []


async def test_a_purchase_must_target_stripe(harness):
    seed(harness, connection_record(scopes="mail.send"))

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).execute(
            purchase_request(target_service="email")
        )

    assert raised.value.status == 422
    assert raised.value.code == "invalid_parameters"


async def test_parameters_must_match_the_category(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).execute(
            request(parameters={"merchant": "Cafe", "amountCents": 10, "currency": "USD"})
        )

    assert raised.value.status == 422
    assert raised.value.code == "invalid_parameters"
    assert adapter.executions == []


async def test_retries_a_retryable_failure_at_most_twice(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    adapter.execute_errors = [
        ProviderCallError("provider_unavailable", "busy", retryable=True),
        ProviderCallError("provider_unavailable", "busy", retryable=True),
    ]
    sleeps = Sleeps()

    result = await executor(harness, sleep=sleeps).execute(request())

    assert result.status == "executed"
    assert len(adapter.executions) == 3
    assert sleeps.delays == [0.25, 0.5]
    assert {call["idempotency_key"] for call in adapter.executions} == {"key-1"}


async def test_exhausted_retries_return_a_typed_failure(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    adapter.execute_errors = [
        ProviderCallError("provider_unavailable", "busy", retryable=True)
        for _ in range(3)
    ]

    result = await executor(harness, sleep=Sleeps()).execute(request())

    assert result.status == "failed"
    assert result.failure_code == "provider_unavailable"
    assert len(adapter.executions) == 3
    assert harness.redis.values["connector:idempotency:execute:key-1"]


async def test_a_non_retryable_failure_is_not_retried(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    adapter.execute_errors = [
        ProviderCallError("provider_rejected", "The provider said no.", retryable=False)
    ]
    sleeps = Sleeps()

    result = await executor(harness, sleep=sleeps).execute(request())

    assert result.status == "failed"
    assert result.failure_code == "provider_rejected"
    assert len(adapter.executions) == 1
    assert sleeps.delays == []


async def test_retry_after_is_honored(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    adapter.execute_errors = [
        ProviderCallError(
            "provider_unavailable", "slow down", retryable=True, retry_after=2.0
        )
    ]
    sleeps = Sleeps()

    result = await executor(harness, sleep=sleeps).execute(request())

    assert result.status == "executed"
    assert sleeps.delays == [2.0]


async def test_an_excessive_retry_after_stops_retrying(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    adapter.execute_errors = [
        ProviderCallError(
            "provider_unavailable", "later", retryable=True, retry_after=60.0
        )
    ]
    sleeps = Sleeps()

    result = await executor(harness, sleep=sleeps).execute(request())

    assert result.status == "failed"
    assert result.failure_code == "provider_unavailable"
    assert len(adapter.executions) == 1
    assert sleeps.delays == []


async def test_a_revocation_during_the_token_load_cancels_before_the_call(harness):
    adapter = recording(harness)
    record = seed(harness, connection_record(scopes="mail.send"))
    vault = RevokingVault(harness.connections, record.id)
    vault.secrets["vault-ref-1"] = _token()
    engine = ActionExecutor(
        connections=harness.connections,
        vault=vault,
        registry=harness.registry,
        redis=harness.redis,
    )

    with pytest.raises(ExecutionRefusal) as raised:
        await engine.execute(request())

    assert raised.value.status == 409
    assert raised.value.code == "grant_revoked"
    assert adapter.executions == []
    assert "connector:idempotency:execute:key-1" not in harness.redis.values


async def test_a_vault_failure_with_an_active_grant_is_a_dependency_problem(harness):
    adapter = recording(harness)
    seed(harness, connection_record(scopes="mail.send"))
    engine = ActionExecutor(
        connections=harness.connections,
        vault=BlindVault(),
        registry=harness.registry,
        redis=harness.redis,
    )

    with pytest.raises(ExecutionRefusal) as raised:
        await engine.execute(request())

    assert raised.value.status == 503
    assert raised.value.code == "dependency_unavailable"
    assert adapter.executions == []
    assert "connector:idempotency:execute:key-1" not in harness.redis.values


async def test_undo_refunds_through_the_refund_capability(harness):
    adapter = recording(harness, provider="stripe", capabilities=STRIPE_CAPABILITIES)
    seed(harness, stripe_connection())

    result = await executor(harness).undo("action-2", undo_request())

    assert result.status == "undone"
    assert result.undo_reference == "undo-1"
    assert adapter.undos == [
        {
            "category": "purchase",
            "external_reference": "pi_123",
            "access_token": "access-token",
            "idempotency_key": "undo-key",
        }
    ]


async def test_a_repeated_undo_key_replays_the_reversal(harness):
    adapter = recording(harness, provider="stripe", capabilities=STRIPE_CAPABILITIES)
    seed(harness, stripe_connection())
    engine = executor(harness)

    first = await engine.undo("action-2", undo_request())
    second = await engine.undo("action-2", undo_request())

    assert first == second
    assert len(adapter.undos) == 1


async def test_execution_and_undo_keys_do_not_collide(harness):
    adapter = recording(harness, provider="stripe", capabilities=STRIPE_CAPABILITIES)
    seed(harness, stripe_connection())
    engine = executor(harness)

    await engine.execute(purchase_request(idempotency_key="shared"))
    await engine.undo("action-2", undo_request(idempotency_key="shared"))

    assert len(adapter.executions) == 1
    assert len(adapter.undos) == 1


async def test_undo_requires_the_refund_scope(harness):
    adapter = recording(harness, provider="stripe", capabilities=STRIPE_CAPABILITIES)
    seed(harness, stripe_connection(scopes="stripe.payment_method.read stripe.charge"))

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).undo("action-2", undo_request())

    assert raised.value.status == 409
    assert raised.value.code == "scope_missing"
    assert "stripe.refund" in raised.value.detail
    assert adapter.undos == []


async def test_undo_returns_a_typed_failure_the_provider_will_not_reverse(harness):
    adapter = recording(harness)
    adapter.undo_result = ProviderUndo(
        status="failed",
        failure_code="unsupported_action",
        failure_reason="A sent message cannot be recalled.",
    )
    seed(harness, connection_record(scopes="mail.send"))

    result = await executor(harness).undo(
        "action-1",
        undo_request(
            category="messaging",
            target_service="email",
            external_reference="message-1",
            idempotency_key="undo-message",
        ),
    )

    assert result.status == "failed"
    assert result.failure_code == "unsupported_action"
    assert result.failure_reason == "A sent message cannot be recalled."


async def test_undo_refuses_a_revoked_grant(harness):
    adapter = recording(harness, provider="stripe", capabilities=STRIPE_CAPABILITIES)
    seed(harness, stripe_connection(status="revoked"))

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).undo("action-2", undo_request())

    assert raised.value.status == 409
    assert raised.value.code == "grant_revoked"
    assert adapter.undos == []


async def test_authentication_handoff_returns_the_hosted_step(harness):
    adapter = recording(harness, provider="stripe", capabilities=STRIPE_CAPABILITIES)
    seed(harness, stripe_connection())

    handoff = await executor(harness).authentication_handoff(
        "action-2",
        AuthenticationRequest(connection_id="connection-1", external_reference="pi_123"),
    )

    assert str(handoff.authentication_url) == "https://pay.example/step"
    assert handoff.expires_at
    assert adapter.handoffs == [
        {"external_reference": "pi_123", "access_token": "access-token"}
    ]


async def test_authentication_handoff_refuses_a_settled_payment(harness):
    adapter = recording(harness, provider="stripe", capabilities=STRIPE_CAPABILITIES)
    seed(harness, stripe_connection())

    async def _raise(**kwargs):
        raise ProviderCallError(
            "not_authenticating", "The payment does not require authentication."
        )

    adapter.authentication_handoff = _raise  # type: ignore[method-assign]

    with pytest.raises(ExecutionRefusal) as raised:
        await executor(harness).authentication_handoff(
            "action-2",
            AuthenticationRequest(
                connection_id="connection-1", external_reference="pi_123"
            ),
        )

    assert raised.value.status == 409
    assert raised.value.code == "not_authenticating"