"""The one path from an Action to a provider call (C-006, FEAT-006, NFR-035).

Every execution checks ownership, grant state, the adapter's declared
capability, and the granted scopes before a provider call and again after the
token load; reserves the idempotency key in Redis before the first call; loads
token material only through the vault; runs the adapter under the type's
connect and read timeouts with at most two bounded retries; and returns a typed
outcome that never carries a token, provider body, or owner content.

No route, schema, or lifecycle handler calls a provider directly, and no
provider branch lives here: the registry supplies the adapter and the adapter
declares what it can do (services/connectors/AGENTS.md).
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any, cast

from app.actions.errors import (
    ExecutionRefusal,
    dependency_unavailable,
    execution_failure_code,
    execution_in_progress,
    grant_inactive,
    grant_revoked,
    invalid_parameters,
    not_authenticating,
    not_found,
    not_refundable,
    provider_unavailable,
    scope_missing,
    undo_failure_code,
    unsupported_capability,
)
from app.actions.idempotency import (
    DEFAULT_TTL_SECONDS,
    IdempotencyStore,
    IdempotencyUnavailable,
    Reservation,
    ReservationState,
)
from app.actions.models import (
    AuthenticationHandoff,
    AuthenticationRequest,
    ExecutionFailureCode,
    ExecutionRequest,
    ExecutionResult,
    UndoFailureCode,
    UndoRequest,
    UndoResult,
    validate_category_target,
)
from app.db.models import ConnectionStatus
from app.db.repository import ConnectionRecord, ConnectionStore
from app.oauth.scopes import missing_scopes
from app.providers.base import (
    CapabilitySpec,
    ProviderAdapter,
    ProviderCallError,
    ProviderExecution,
    ProviderUndo,
    TokenBundle,
)
from app.providers.registry import ProviderRegistry
from app.vault.client import VaultClient, VaultError

logger = logging.getLogger("app.actions.executor")

Sleep = Callable[[float], Awaitable[None]]
RefusalFactory = Callable[[str], ExecutionRefusal]

# The first call plus at most two retries (services/connectors/AGENTS.md).
MAX_ATTEMPTS = 3

# A provider may ask for a longer pause than a request can hold. Above this
# bound the call is reported as unavailable instead of retried early.
MAX_RETRY_DELAY_SECONDS = 5.0
_BACKOFF_SECONDS = (0.25, 0.5)

# Adapter errors that mean the request itself is wrong. They are raised before
# the adapter touches the network, so nothing has to be recorded as an outcome.
_REQUEST_ERRORS = frozenset({"invalid_parameters", "unsupported_action"})

_MAX_REASON_LENGTH = 300


class ActionExecutor:
    """Execute and undo one approved action, once, through its adapter."""

    def __init__(
        self,
        *,
        connections: ConnectionStore,
        vault: VaultClient,
        registry: ProviderRegistry,
        redis,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
        sleep: Sleep | None = None,
        max_attempts: int = MAX_ATTEMPTS,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must allow at least the first call")
        self._connections = connections
        self._vault = vault
        self._registry = registry
        self._idempotency = IdempotencyStore(redis, ttl_seconds=ttl_seconds)
        self._sleep = sleep or asyncio.sleep
        self._max_attempts = max_attempts

    async def execute(self, request: ExecutionRequest) -> ExecutionResult:
        """Perform one approved action at its provider, once per idempotency key."""
        started = time.perf_counter()
        # The category and its parameters are checked before any dependency or
        # provider call (C-006, FEAT-006).
        request.validated_parameters()
        record, adapter = await self._authorize(
            connection_id=request.connection_id,
            owner_user_id=request.owner_user_id,
            capability=request.category,
            refusal=unsupported_capability,
        )
        reservation = await self._reserve("execute", request.idempotency_key)
        if reservation.state is ReservationState.REPLAYED:
            return ExecutionResult.model_validate(reservation.outcome)
        if reservation.state is ReservationState.IN_PROGRESS:
            raise execution_in_progress()

        called = False
        try:
            token = await self._load_token(record)
            # The same check again, immediately before the provider call: a
            # revocation that lands while the token loads cancels the action
            # before any external change (NFR-035).
            record, adapter = await self._authorize(
                connection_id=request.connection_id,
                owner_user_id=request.owner_user_id,
                capability=request.category,
                refusal=unsupported_capability,
            )
            called = True
            result = await self._call_execute(adapter, request, token.access_token)
        except ExecutionRefusal:
            # The refusal precedes any external change, so a retry may claim the
            # key again.
            await self._idempotency.release(
                operation="execute", key=request.idempotency_key
            )
            raise
        except Exception:
            # Past the call boundary an unexpected failure may follow an applied
            # change; keep the reservation so a retry cannot repeat it.
            if not called:
                await self._idempotency.release(
                    operation="execute", key=request.idempotency_key
                )
            raise

        await self._record("execute", request.idempotency_key, result)
        self._log_outcome(
            "executed",
            request.action_id,
            record,
            adapter,
            result.status,
            started,
        )
        return result

    async def undo(self, action_id: str, request: UndoRequest) -> UndoResult:
        """Reverse an executed action at its provider, once per idempotency key."""
        started = time.perf_counter()
        validate_category_target(request.category, request.target_service)
        capability = _undo_capability(request.category)
        refusal: RefusalFactory = lambda _capability: not_refundable(  # noqa: E731
            "This connection cannot reverse the action at its provider."
        )
        record, adapter = await self._authorize(
            connection_id=request.connection_id,
            owner_user_id=None,
            capability=capability,
            refusal=refusal,
        )
        reservation = await self._reserve("undo", request.idempotency_key)
        if reservation.state is ReservationState.REPLAYED:
            return UndoResult.model_validate(reservation.outcome)
        if reservation.state is ReservationState.IN_PROGRESS:
            raise execution_in_progress()

        called = False
        try:
            token = await self._load_token(record)
            record, adapter = await self._authorize(
                connection_id=request.connection_id,
                owner_user_id=None,
                capability=capability,
                refusal=refusal,
            )
            called = True
            result = await self._call_undo(adapter, request, token.access_token)
        except ExecutionRefusal:
            await self._idempotency.release(
                operation="undo", key=request.idempotency_key
            )
            raise
        except Exception:
            if not called:
                await self._idempotency.release(
                    operation="undo", key=request.idempotency_key
                )
            raise

        await self._record("undo", request.idempotency_key, result)
        self._log_outcome(
            "undone", action_id, record, adapter, result.status, started
        )
        return result

    async def authentication_handoff(
        self, action_id: str, request: AuthenticationRequest
    ) -> AuthenticationHandoff:
        """Resume the provider-hosted step for a challenged purchase (NFR-040)."""
        refusal: RefusalFactory = lambda _capability: not_authenticating(  # noqa: E731
            "This connection has no purchase awaiting authentication."
        )
        record, adapter = await self._authorize(
            connection_id=request.connection_id,
            owner_user_id=None,
            capability="purchase",
            refusal=refusal,
        )
        token = await self._load_token(record)
        record, adapter = await self._authorize(
            connection_id=request.connection_id,
            owner_user_id=None,
            capability="purchase",
            refusal=refusal,
        )
        handoff = await self._call_authentication_handoff(adapter, request, token)
        logger.info(
            "authentication handoff",
            extra={
                "actionId": action_id,
                "connectionId": record.id,
                "provider": adapter.provider,
            },
        )
        return handoff

    async def _authorize(
        self,
        *,
        connection_id: str,
        owner_user_id: str | None,
        capability: str,
        refusal: RefusalFactory,
    ) -> tuple[ConnectionRecord, ProviderAdapter]:
        """Prove ownership, grant state, capability, and scope in one place."""
        record = await self._connections.get(connection_id)
        if record is None or (
            owner_user_id is not None and record.user_id != owner_user_id
        ):
            raise not_found()
        adapter = self._registry.get(record.provider)
        if adapter is None or not adapter.configured():
            raise provider_unavailable("The provider connection is not configured.")
        self._require_active(record)
        spec: CapabilitySpec | None = adapter.capabilities.get(capability)
        if spec is None:
            raise refusal(capability)
        missing = missing_scopes(record.scopes, spec.scopes)
        if missing:
            raise scope_missing(missing)
        return record, adapter

    def _require_active(self, record: ConnectionRecord) -> None:
        if record.status == ConnectionStatus.REVOKED.value:
            raise grant_revoked()
        if record.status != ConnectionStatus.ACTIVE.value:
            raise grant_inactive()

    async def _load_token(self, record: ConnectionRecord) -> TokenBundle:
        """Resolve the vault reference; token material never leaves this call."""
        if not record.token_ref:
            raise grant_revoked()
        try:
            return await self._vault.load(record.token_ref)
        except VaultError as exc:
            # A revocation deletes the secret before this read. Report the grant
            # state rather than a vault outage when that is what happened.
            latest = await self._connections.get(record.id)
            if latest is not None:
                self._require_active(latest)
            raise dependency_unavailable("The token vault could not be read.") from exc

    async def _reserve(self, operation: str, key: str) -> Reservation:
        try:
            return await self._idempotency.reserve(operation=operation, key=key)
        except IdempotencyUnavailable as exc:
            # Never call the provider without a reservation.
            raise dependency_unavailable(
                "The idempotency store is unavailable; the action was not attempted."
            ) from exc

    async def _record(self, operation: str, key: str, outcome: Any) -> None:
        payload = outcome.model_dump(by_alias=True, mode="json", exclude_none=True)
        await self._idempotency.record(operation=operation, key=key, outcome=payload)

    async def _call_execute(
        self,
        adapter: ProviderAdapter,
        request: ExecutionRequest,
        access_token: str,
    ) -> ExecutionResult:
        """Call the adapter with bounded retries and return a typed outcome.

        The adapter marks a failure retryable only for a connection failure, a
        429, or a 5xx, so a decline or a rejected request is never repeated.
        Every attempt carries the action's idempotency key, so a provider that
        detects duplicates treats the attempts as one call (C-006, NFR-040).
        """
        for attempt in range(1, self._max_attempts + 1):
            try:
                execution = await adapter.execute(
                    category=request.category,
                    parameters=dict(request.parameters),
                    access_token=access_token,
                    idempotency_key=request.idempotency_key,
                )
            except ProviderCallError as exc:
                if exc.code in _REQUEST_ERRORS:
                    raise _request_problem(exc, request.category) from exc
                if not exc.retryable or attempt >= self._max_attempts:
                    return _failed_execution(exc)
                delay = _retry_delay(exc, attempt)
                if delay is None:
                    return _failed_execution(exc)
                _log_retry(adapter, request.action_id, attempt)
                await self._sleep(delay)
                continue
            return _execution_result(execution)
        # The loop always returns; this keeps the type checker satisfied.
        raise provider_unavailable("The provider could not complete the action.")

    async def _call_undo(
        self,
        adapter: ProviderAdapter,
        request: UndoRequest,
        access_token: str,
    ) -> UndoResult:
        for attempt in range(1, self._max_attempts + 1):
            try:
                undo = await adapter.undo(
                    category=request.category,
                    external_reference=request.external_reference,
                    access_token=access_token,
                    idempotency_key=request.idempotency_key,
                )
            except ProviderCallError as exc:
                if exc.code == "invalid_parameters":
                    raise invalid_parameters(
                        "The provider rejected the reversal request."
                    ) from exc
                if not exc.retryable or attempt >= self._max_attempts:
                    return _failed_undo(exc)
                delay = _retry_delay(exc, attempt)
                if delay is None:
                    return _failed_undo(exc)
                _log_retry(adapter, request.external_reference, attempt)
                await self._sleep(delay)
                continue
            return _undo_result(undo)
        raise provider_unavailable("The provider could not complete the reversal.")

    async def _call_authentication_handoff(
        self,
        adapter: ProviderAdapter,
        request: AuthenticationRequest,
        token: TokenBundle,
    ) -> AuthenticationHandoff:
        for attempt in range(1, self._max_attempts + 1):
            try:
                execution = await adapter.authentication_handoff(
                    external_reference=request.external_reference,
                    access_token=token.access_token,
                )
            except ProviderCallError as exc:
                if exc.code in {"not_authenticating", "provider_rejected"}:
                    raise not_authenticating(
                        "The payment does not need authentication any more."
                    ) from exc
                if not exc.retryable or attempt >= self._max_attempts:
                    raise provider_unavailable(
                        "The provider could not resume the authentication step."
                    ) from exc
                delay = _retry_delay(exc, attempt)
                if delay is None:
                    raise provider_unavailable(
                        "The provider could not resume the authentication step."
                    ) from exc
                _log_retry(adapter, request.external_reference, attempt)
                await self._sleep(delay)
                continue
            if (
                execution.status != "authenticating"
                or not execution.authentication_url
                or execution.authentication_expires_at is None
            ):
                raise not_authenticating(
                    "The payment does not need authentication any more."
                )
            return AuthenticationHandoff(
                authentication_url=execution.authentication_url,
                expires_at=execution.authentication_expires_at,
            )
        raise provider_unavailable("The provider could not resume the authentication step.")

    def _log_outcome(
        self,
        operation: str,
        action_id: str,
        record: ConnectionRecord,
        adapter: ProviderAdapter,
        outcome: str,
        started: float,
    ) -> None:
        # Ids, provider, outcome, and latency only; parameters and token
        # material never enter a log line (services/connectors/AGENTS.md).
        logger.info(
            f"action {operation}",
            extra={
                "actionId": action_id,
                "connectionId": record.id,
                "provider": adapter.provider,
                "outcome": outcome,
                "latencyMs": round((time.perf_counter() - started) * 1000, 1),
            },
        )


def _undo_capability(category: str) -> str:
    """A purchase is reversed by the refund capability; others by their own."""
    return "refund" if category == "purchase" else category


def _retry_delay(exc: ProviderCallError, attempt: int) -> float | None:
    """Honor Retry-After, or back off; None means the pause is too long."""
    if exc.retry_after is not None:
        return exc.retry_after if exc.retry_after <= MAX_RETRY_DELAY_SECONDS else None
    return _BACKOFF_SECONDS[min(attempt, len(_BACKOFF_SECONDS)) - 1]


def _log_retry(adapter: ProviderAdapter, reference: str, attempt: int) -> None:
    logger.warning(
        "retrying provider call",
        extra={
            "provider": adapter.provider,
            "reference": reference,
            "attempt": attempt,
        },
    )


def _request_problem(exc: ProviderCallError, category: str) -> ExecutionRefusal:
    if exc.code == "unsupported_action":
        return unsupported_capability(category)
    return invalid_parameters("The provider rejected the action parameters.")


def _reason(value: str | None) -> str:
    if value:
        return value.strip()[:_MAX_REASON_LENGTH]
    return "The provider did not complete the action."


def _execution_result(execution: ProviderExecution) -> ExecutionResult:
    if execution.status == "authenticating":
        if (
            not execution.authentication_url
            or execution.authentication_expires_at is None
        ):
            return ExecutionResult(
                status="failed",
                reversible=False,
                failure_code="provider_rejected",
                failure_reason="The provider did not return an authentication step.",
            )
        return ExecutionResult(
            status="authenticating",
            external_reference=execution.external_reference,
            reversible=False,
            authentication=AuthenticationHandoff(
                authentication_url=execution.authentication_url,
                expires_at=execution.authentication_expires_at,
            ),
        )
    if execution.status == "failed":
        return _failed_execution(
            ProviderCallError(
                code=execution.failure_code or "provider_rejected",
                detail=execution.failure_reason or "",
                retryable=False,
            )
        )
    return ExecutionResult(
        status="executed",
        external_reference=execution.external_reference,
        reversible=execution.reversible,
    )


def _failed_execution(exc: ProviderCallError) -> ExecutionResult:
    return ExecutionResult(
        status="failed",
        reversible=False,
        failure_code=cast(ExecutionFailureCode, execution_failure_code(exc.code)),
        failure_reason=_reason(exc.detail),
    )


def _undo_result(undo: ProviderUndo) -> UndoResult:
    if undo.status == "undone":
        return UndoResult(status="undone", undo_reference=undo.undo_reference)
    return UndoResult(
        status="failed",
        failure_code=cast(UndoFailureCode, undo_failure_code(undo.failure_code)),
        failure_reason=_reason(undo.failure_reason),
    )


def _failed_undo(exc: ProviderCallError) -> UndoResult:
    return UndoResult(
        status="failed",
        failure_code=cast(UndoFailureCode, undo_failure_code(exc.code)),
        failure_reason=_reason(exc.detail),
    )


__all__ = ["MAX_ATTEMPTS", "MAX_RETRY_DELAY_SECONDS", "ActionExecutor"]