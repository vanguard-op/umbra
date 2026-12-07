"""Test doubles for the C-006 execution boundary, grants, and thread consent.

The tests never open a socket: the connector client, the connection grant read,
and the thread's consent/scope read are replaced here, and every assertion about
an external call reads the recorded request instead (services/api/AGENTS.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from app.actions.scope import ThreadExecutionContext
from app.gateway.connector_client import ConnectorProblem, ConnectorUnavailable
from app.gateway.connector_contract import (
    AuthenticationHandoffModel,
    AuthenticationRequestModel,
    ExecutionRequestModel,
    ExecutionResultModel,
    UndoRequestModel,
    UndoResultModel,
)
from app.persistence.models.enums import (
    ConnectionProvider,
    ConnectionStatus,
    ShadowConsent,
    TargetService,
)
from app.policy.resolver import ResolutionScope


def executed(*, reference: str = "cal-event-1", reversible: bool = True) -> ExecutionResultModel:
    """A successful provider outcome."""
    return ExecutionResultModel(
        status="executed",
        externalReference=reference,
        reversible=reversible,
    )


def failed(
    code: str = "declined",
    reason: str = "The card issuer declined the payment.",
) -> ExecutionResultModel:
    """A typed provider decline."""
    return ExecutionResultModel(
        status="failed",
        reversible=False,
        failureCode=code,
        failure_reason=reason,
    )


def authenticating(reference: str = "pi_123") -> ExecutionResultModel:
    """A challenged purchase: no confirmed charge, a Stripe-hosted step."""
    return ExecutionResultModel(
        status="authenticating",
        externalReference=reference,
        reversible=False,
        authentication=AuthenticationHandoffModel(
            authenticationUrl="https://checkout.stripe.com/c/pay/cs_test_123",
            expiresAt=datetime(2026, 12, 12, tzinfo=UTC),
        ),
    )


class FakeConnector:
    """The C-006 client, recording every request and replaying per key.

    A repeated key returns the first recorded outcome, exactly as the connector
    service does, so a test can prove the API never reaches a provider twice.
    """

    def __init__(self) -> None:
        self.executions: list[ExecutionRequestModel] = []
        self.undos: list[tuple[str, UndoRequestModel]] = []
        self.authentications: list[tuple[str, AuthenticationRequestModel]] = []
        self.execution_result: ExecutionResultModel = executed()
        self.undo_result: UndoResultModel = UndoResultModel(status="undone", undoReference="re_1")
        self.handoff = AuthenticationHandoffModel(
            authenticationUrl="https://checkout.stripe.com/c/pay/cs_test_123",
            expiresAt=datetime(2026, 12, 12, tzinfo=UTC),
        )
        self.failures: list[Exception] = []
        self.undo_failures: list[Exception] = []
        self.authentication_failures: list[Exception] = []
        self._outcomes: dict[str, ExecutionResultModel] = {}
        self._undo_outcomes: dict[str, UndoResultModel] = {}

    async def execute(self, request: ExecutionRequestModel) -> ExecutionResultModel:
        self.executions.append(request)
        if self.failures:
            raise self.failures.pop(0)
        recorded = self._outcomes.get(request.idempotency_key)
        if recorded is not None:
            return recorded
        self._outcomes[request.idempotency_key] = self.execution_result
        return self.execution_result

    async def undo(
        self, action_id: str, request: UndoRequestModel
    ) -> UndoResultModel:
        self.undos.append((action_id, request))
        if self.undo_failures:
            raise self.undo_failures.pop(0)
        recorded = self._undo_outcomes.get(request.idempotency_key)
        if recorded is not None:
            return recorded
        self._undo_outcomes[request.idempotency_key] = self.undo_result
        return self.undo_result

    async def authentication(
        self, action_id: str, request: AuthenticationRequestModel
    ) -> AuthenticationHandoffModel:
        self.authentications.append((action_id, request))
        if self.authentication_failures:
            raise self.authentication_failures.pop(0)
        return self.handoff

    @property
    def unique_execution_keys(self) -> set[str]:
        return {request.idempotency_key for request in self.executions}


@dataclass
class FakeGrant:
    """One connected grant as the executor reads it, without token material."""

    id: str
    provider: ConnectionProvider
    scopes: str
    status: ConnectionStatus


class FakeGrants:
    """The connection service's grant read, keyed by the action's target service."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, TargetService]] = []
        self.by_target: dict[TargetService, FakeGrant | None] = {}
        self.status_by_target: dict[TargetService, ConnectionStatus] = {}

    def set_status(self, target_service: TargetService, status: ConnectionStatus) -> None:
        self.status_by_target[target_service] = status

    async def latest_grant_for(
        self, *, owner_user_id: str, target_service: TargetService
    ) -> FakeGrant | None:
        self.calls.append((owner_user_id, target_service))
        if target_service is TargetService.NONE:
            return None
        if target_service in self.by_target:
            return self.by_target[target_service]
        provider = (
            ConnectionProvider.STRIPE
            if target_service is TargetService.STRIPE
            else ConnectionProvider.GOOGLE
        )
        return FakeGrant(
            id=f"connection-{target_service.value}",
            provider=provider,
            scopes="scope",
            status=self.status_by_target.get(
                target_service, ConnectionStatus.ACTIVE
            ),
        )


class FakeThreadScope:
    """The thread facts an execution re-checks (consent and policy scope)."""

    def __init__(
        self,
        *,
        shadow_thread: bool = False,
        consent: ShadowConsent | None = None,
        scope: ResolutionScope | None = None,
        failure: Exception | None = None,
    ) -> None:
        self.shadow_thread = shadow_thread
        self.consent = consent
        self.scope = scope
        self.failure = failure
        self.calls: list[tuple[str, str]] = []

    async def execution_context(
        self, *, thread_id: str, owner_user_id: str
    ) -> ThreadExecutionContext:
        self.calls.append((thread_id, owner_user_id))
        if self.failure is not None:
            raise self.failure
        return ThreadExecutionContext(
            scope=self.scope,
            shadow_consent=self.consent,
            shadow_thread=self.shadow_thread,
        )

    async def resolve(
        self, *, thread_id: str, owner_user_id: str
    ) -> ResolutionScope | None:
        return (await self.execution_context(
            thread_id=thread_id, owner_user_id=owner_user_id
        )).scope


async def no_sleep(_seconds: float) -> None:
    """Skip the retry backoff in tests."""


def gone() -> ConnectorProblem:
    """A connector refusal that proves the grant is revoked."""
    return ConnectorProblem(status=409, code="grant_revoked", detail="The grant is revoked.")


def unavailable() -> ConnectorUnavailable:
    """A connector outage with no provider call proven."""
    return ConnectorUnavailable("The connector service did not answer.")


__all__ = [
    "FakeConnector",
    "FakeGrant",
    "FakeGrants",
    "FakeThreadScope",
    "authenticating",
    "executed",
    "failed",
    "gone",
    "no_sleep",
    "unavailable",
]