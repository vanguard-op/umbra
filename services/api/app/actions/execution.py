"""Execute and undo actions through the C-006 connector service (FEAT-006, FEAT-008).

The executor is the only path from an Action to an external change. It re-checks
the four conditions the specification requires before any provider call — the
current policy decision, the recipient's consent, the connected grant's state,
and the approval the plan was bound to — then sends one idempotent C-006
execution request and records the typed outcome on the action. A refused
condition cancels the action before the call; a provider decline is a recorded
failure, never a transport error.

The connector owns provider retries and the native idempotency key, so this
module retries only its own call to the connector (a connection failure, a 5xx,
or a 429) at most twice with the same derived key, as FEAT-006 states. The key is
derived from the thread, the owner, and the plan hash, so a client retry with a
new header key still cannot create a second email, event, or payment.

A challenged purchase holds the action in ``authenticating`` with no confirmed
charge. The Stripe-hosted step is a capability secret: it is returned to the
client by the authentication route and never stored, logged, or placed in
``Action.externalReference`` (NFR-040, C-001). The provider's own lifecycle event
settles the action afterwards — executed on ``payment_succeeded``, failed on an
abandoned or expired challenge, undone on ``refund_succeeded`` — through
``apply_provider_event``, which the gateway calls after the connector verifies
the notification (C-006, NFR-040).

Every execution, cancellation, failure, and undo appends its audit entry in the
same unit of work as the status change (NFR-021). No connector token, card
datum, authentication URL, or owner content enters an audit reason or a log line.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Protocol, TypeVar

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.actions import repository
from app.actions.events import ActionAnalytics
from app.actions.models import Action, Approval
from app.actions.notifications import ActionNotifier
from app.actions.schemas import ActionAuthentication, ActionModel, validate_parameters
from app.actions.scope import (
    NoThreadPolicyScope,
    ThreadExecutionContext,
    ThreadExecutionScope,
)
from app.actions.service import (
    POLICY_CATEGORY,
    PolicyEvaluator,
    action_model,
    approval_requirement,
)
from app.audit import service as audit_service
from app.audit.schemas import AuditEntry
from app.errors import ProblemException
from app.gateway.connector_client import ConnectorProblem, ConnectorUnavailable
from app.gateway.connector_contract import (
    AuthenticationHandoffModel,
    AuthenticationRequestModel,
    ExecutionRequestModel,
    ExecutionResultModel,
    ProviderEventModel,
    UndoRequestModel,
    UndoResultModel,
)
from app.persistence.database import Database
from app.persistence.models._common import utcnow
from app.persistence.models.enums import (
    ActionClass,
    ActionStatus,
    ActorRole,
    ApprovalStatus,
    AuditTargetType,
    ConnectionProvider,
    ConnectionStatus,
    PolicyDecision,
    ShadowConsent,
    TargetService,
)
from app.policy.service import PolicyService

# The first attempt plus at most two retries (FEAT-006).
_MAX_CONNECTOR_ATTEMPTS = 3
_BACKOFF_SECONDS = (0.25, 0.5)
# A connector that asks for a longer pause than a request can hold is reported
# as unavailable instead of retried early.
_MAX_RETRY_AFTER_SECONDS = 5.0
_MAX_AUDIT_REASON_LENGTH = 500

_NOT_EXECUTABLE = "This action cannot be executed in its current state."
_AUTHENTICATING = "This action is waiting on the authentication step at Stripe."
_PLAN_CHANGED = (
    "The action plan changed after it was approved, so nothing was executed. "
    "Ask the shadow for a fresh approval."
)
_APPROVAL_MISSING = "This action needs the owner's approval before it can run."
_INVALID_PLAN = (
    "The action parameters do not match its category, so nothing was executed."
)
_CONSENT_WITHDRAWN = (
    "The recipient withdrew consent, so the action was cancelled before it ran."
)
_POLICY_BLOCKED = "Policy no longer allows this action, so it was cancelled before it ran."
_CONNECTION_REVOKED = (
    "The connected account was revoked, so the action was cancelled before it ran."
)
_RECONNECT = "Reconnect the account in Connections before this action can run."
_PROVIDER_FAILED = "The provider could not complete the action."
_RETRY_LATER = (
    "The provider is still confirming an earlier attempt. Try again in a moment."
)
_NOT_UNDOABLE = "This action is not in a reversible state."
_NOT_REFUNDABLE = (
    "The provider will not refund this action. Action Detail explains the manual path."
)
_REFUND_REJECTED = (
    "The provider did not reverse the action. It stays executed; Action Detail "
    "explains the manual path."
)
_NOT_AUTHENTICATING = "This action is not waiting on an authentication step."
_AUTHENTICATION_SETTLED = "The payment no longer needs an authentication step."
_AUTHENTICATION_REVOKED = (
    "The Stripe connection is not active, so no authentication step can be issued."
)

# A connector refusal that proves the grant itself is gone cancels the action.
# A grant that needs reconnecting pauses it, an in-progress attempt asks the
# client to retry, and everything else is recorded as a typed failure.
_GRANT_GONE_PROBLEMS = frozenset({"grant_revoked", "not_found"})
_GRANT_UNUSABLE_PROBLEMS = frozenset({"connection_inactive", "scope_missing"})
_IN_PROGRESS_PROBLEMS = frozenset({"rate_limited"})

# The one plain-language reason a failed action shows on Action Detail
# (FEAT-006, FEAT-008, Screen 16, C-001 revision 12). Every entry is written by
# the product from the outcome it observed; the connector's transport-only
# failure text is never stored, so no provider response body, token, or card
# datum can reach the owner.
_FAILURE_REASONS: dict[str, str] = {
    "declined": (
        "The payment was declined, so nothing was charged. Try another payment "
        "method or check with your card issuer."
    ),
    "insufficient_funds": (
        "The payment failed for insufficient funds, so nothing was charged. Try "
        "another payment method or top up the account."
    ),
    "payment_method_expired": (
        "The saved payment method has expired, so nothing was charged. Update "
        "the card in Connections and propose the purchase again."
    ),
    "authentication_abandoned": (
        "The authentication step was not completed, so nothing was charged. "
        "Start the purchase again when you are ready."
    ),
    "authentication_expired": (
        "The authentication step expired, so nothing was charged. Start the "
        "purchase again to try once more."
    ),
    "provider_rejected": (
        "The connected service rejected the action, so nothing changed. Check "
        "the account in Connections, then ask the shadow to try again."
    ),
    "provider_unavailable": (
        "The connected service could not be reached, so nothing changed. Try "
        "again in a moment."
    ),
    "invalid_parameters": (
        "The action plan did not match what the service needs, so nothing was "
        "sent. Ask the shadow to propose it again."
    ),
    "unsupported_action": (
        "The connected service does not support this action, so nothing was "
        "sent. Ask the shadow for another way to do this."
    ),
    "grant_revoked": (
        "The connected account was disconnected before the action ran, so "
        "nothing changed. Reconnect it in Connections and try again."
    ),
    "scope_missing": (
        "The connected account is missing a permission this action needs, so "
        "nothing was sent. Reconnect it in Connections and try again."
    ),
}
_DEFAULT_FAILURE_REASON = (
    "The connected service could not complete the action, so nothing changed. "
    "Try again, or check the account in Connections."
)
# A lifecycle event that ends a challenged purchase without a confirmed charge.
_PROVIDER_FAILURE_REASONS: dict[str, str] = {
    "payment_failed": _FAILURE_REASONS["declined"],
    "authentication_abandoned": _FAILURE_REASONS["authentication_abandoned"],
    "authentication_expired": _FAILURE_REASONS["authentication_expired"],
}
_FAILED_PROBLEMS = frozenset(
    {"invalid_parameters", "unsupported_action", "provider_rejected"}
)
_UNREACHABLE_PROBLEMS = frozenset({"provider_unavailable", "dependency_unavailable"})

# The lifecycle events that settle an action this executor started.
_SETTLED_EXECUTED = frozenset({"payment_succeeded", "authentication_completed"})
_SETTLED_FAILED = frozenset(
    {"payment_failed", "authentication_abandoned", "authentication_expired"}
)
_SETTLED_UNDONE = frozenset({"refund_succeeded"})

T = TypeVar("T")


class ConnectorExecution(Protocol):
    """The C-006 calls the executor makes through the connector service."""

    async def execute(self, request: ExecutionRequestModel) -> ExecutionResultModel: ...

    async def undo(
        self, action_id: str, request: UndoRequestModel
    ) -> UndoResultModel: ...

    async def authentication(
        self, action_id: str, request: AuthenticationRequestModel
    ) -> AuthenticationHandoffModel: ...


class ConnectionGrantView(Protocol):
    """The grant facts the executor re-checks, without token material."""

    id: str
    provider: ConnectionProvider
    scopes: str
    status: ConnectionStatus


class ConnectionGrants(Protocol):
    """The connection service's grant read, scoped by owner and target service."""

    async def latest_grant_for(
        self, *, owner_user_id: str, target_service: TargetService
    ) -> ConnectionGrantView | None: ...


def execution_idempotency_key(action: Action) -> str:
    """Derive the C-006 key from the thread, the owner, and the plan hash.

    Architecture: the Action Executor's key is derived from the thread, the
    owner, the action plan hash, and the approved parameters. A client retry with
    a fresh ``Idempotency-Key`` therefore still reaches the connector with this
    key, and its recorded outcome is replayed instead of charging twice
    (FEAT-006, NFR-040).
    """
    return f"{action.thread_id}:{action.owner_user_id}:exec:{_plan_hash(action)}"


def undo_idempotency_key(action: Action) -> str:
    """Derive the undo key from the action and its approved plan (C-006)."""
    return f"{action.id}:undo:{_plan_hash(action)}"


def _plan_hash(action: Action) -> str:
    plan = {
        "threadId": action.thread_id,
        "ownerUserId": action.owner_user_id,
        "category": action.category.value,
        "targetService": action.target_service.value,
        "description": action.description,
        "parameters": dict(action.parameters),
        "costCents": action.cost_cents,
    }
    return hashlib.sha256(
        json.dumps(plan, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


class ActionExecutionService:
    """Execute, undo, and settle one action through its provider."""

    def __init__(
        self,
        *,
        database: Database,
        connector: ConnectorExecution,
        connections: ConnectionGrants,
        policy: PolicyEvaluator | None = None,
        thread_scope: ThreadExecutionScope | None = None,
        analytics: ActionAnalytics | None = None,
        notifier: ActionNotifier | None = None,
        clock: Callable[[], datetime] = utcnow,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._database = database
        self._connector = connector
        self._connections = connections
        self._policy = policy
        self._thread_scope = thread_scope or NoThreadPolicyScope()
        self._analytics = analytics or ActionAnalytics()
        self._notifier = notifier
        self._clock = clock
        self._sleep = sleep

    # -- Execution ---------------------------------------------------------

    async def execute(self, *, owner_user_id: str, action_id: str) -> ActionModel:
        """Perform one allowed or approved action at its provider, once.

        A cancelled condition, an approval that no longer binds the in-force
        plan, or a state that cannot execute is refused before the connector is
        called. A connector or provider failure after the call is recorded on the
        action; the response is the Action after the attempt (C-001).
        """
        now = self._clock()
        refusal: ProblemException | None = None
        result: ActionModel | None = None
        async with self._database.unit_of_work() as uow:
            action = await repository.get_action(
                uow.session, owner_user_id=owner_user_id, action_id=action_id
            )
            if action is None:
                raise ProblemException(status=404, detail="The action was not found.")
            _require_executable_state(action)
            _require_plan_in_force(action)
            approval = await repository.get_approval_for_action(uow.session, action.id)
            _require_decision_holds(action, approval)

            context = await self._thread_scope.execution_context(
                thread_id=action.thread_id, owner_user_id=owner_user_id
            )
            if _consent_withdrawn(context):
                _cancel(action)
                await self._record(
                    uow.session,
                    action,
                    owner_user_id=owner_user_id,
                    action_name="cancel_action",
                    reason=_CONSENT_WITHDRAWN,
                )
                refusal = ProblemException(status=403, detail=_CONSENT_WITHDRAWN)
            else:
                policy = self._policy or PolicyService.for_session(uow.session)
                resolution = await policy.resolve_for_user(
                    owner_user_id,
                    action_category=POLICY_CATEGORY[action.category],
                    scope=context.scope,
                    spend_cents=action.cost_cents,
                    now=now,
                )
                needs_approval, _window = approval_requirement(
                    resolution, action.risk_level
                )
                if resolution.decision is PolicyDecision.BLOCK:
                    _cancel(action)
                    await self._record(
                        uow.session,
                        action,
                        owner_user_id=owner_user_id,
                        action_name="cancel_action",
                        reason=_POLICY_BLOCKED,
                    )
                    refusal = ProblemException(status=403, detail=_POLICY_BLOCKED)
                elif needs_approval and action.status is not ActionStatus.APPROVED:
                    refusal = ProblemException(status=409, detail=_APPROVAL_MISSING)
                else:
                    grant = await self._grant_for(action, owner_user_id)
                    # An in-product target makes no provider call, so it needs
                    # no grant to be active (C-006, FEAT-006).
                    grant_refusal = (
                        None
                        if action.target_service is TargetService.NONE
                        else _grant_refusal(grant)
                    )
                    if grant_refusal is not None:
                        if _grant_is_revoked(grant):
                            _cancel(action)
                            await self._record(
                                uow.session,
                                action,
                                owner_user_id=owner_user_id,
                                action_name="cancel_action",
                                reason=_CONNECTION_REVOKED,
                            )
                            refusal = ProblemException(
                                status=403, detail=_CONNECTION_REVOKED
                            )
                        else:
                            refusal = grant_refusal
                    else:
                        try:
                            result = await self._execute_action(
                                uow.session,
                                action,
                                grant=grant,
                                owner_user_id=owner_user_id,
                                now=now,
                            )
                        except _GrantGone:
                            _cancel(action)
                            await self._record(
                                uow.session,
                                action,
                                owner_user_id=owner_user_id,
                                action_name="cancel_action",
                                reason=_CONNECTION_REVOKED,
                            )
                            refusal = ProblemException(
                                status=403, detail=_CONNECTION_REVOKED
                            )
                        except _GrantUnusable:
                            refusal = ProblemException(status=403, detail=_RECONNECT)
                        except _RetryLater:
                            refusal = ProblemException(status=503, detail=_RETRY_LATER)

        if refusal is not None:
            raise refusal
        assert result is not None
        await self._record_outcome(result)
        return result

    async def _execute_action(
        self,
        session: AsyncSession,
        action: Action,
        *,
        grant: ConnectionGrantView | None,
        owner_user_id: str,
        now: datetime,
    ) -> ActionModel:
        """Send one execution request and record its typed outcome.

        A target service of ``none`` makes no provider call: the action is an
        in-product data share, so it is recorded executed without an external
        reference and without an undo (FEAT-006, C-006).
        """
        outcome: ExecutionResultModel
        if grant is None:
            outcome = ExecutionResultModel(
                status="executed", reversible=False, externalReference=None
            )
        else:
            outcome = await self._attempt_execution(action, grant)
        _apply_execution_result(action, outcome, now=now)
        await self._record(
            session,
            action,
            owner_user_id=owner_user_id,
            action_name="execute_action",
            reason=_execution_reason(outcome),
        )
        return action_model(action)

    async def _attempt_execution(
        self, action: Action, grant: ConnectionGrantView
    ) -> ExecutionResultModel:
        """Call the connector, mapping a refusal or outage onto the action."""
        request = ExecutionRequestModel(
            actionId=action.id,
            ownerUserId=action.owner_user_id,
            connectionId=grant.id,
            category=action.category,
            targetService=action.target_service,
            parameters=_validated_plan(action),
            idempotencyKey=execution_idempotency_key(action),
        )
        try:
            return await self._retrying(lambda: self._connector.execute(request))
        except ConnectorUnavailable:
            return _failed("provider_unavailable")
        except ConnectorProblem as problem:
            if problem.code in _GRANT_GONE_PROBLEMS:
                raise _GrantGone from problem
            if problem.code in _GRANT_UNUSABLE_PROBLEMS:
                raise _GrantUnusable from problem
            if problem.code in _IN_PROGRESS_PROBLEMS:
                raise _RetryLater from problem
            code = (
                problem.code
                if problem.code in _FAILED_PROBLEMS
                else "provider_rejected"
            )
            return _failed(code)

    # -- Undo --------------------------------------------------------------

    async def undo(self, *, owner_user_id: str, action_id: str) -> ActionModel:
        """Reverse one reversible executed action at its provider.

        A purchase is refunded in full and reported undone only after the
        connector confirms it. A provider that will not refund leaves the action
        executed and marks it not reversible; any other rejection leaves it
        executed and returns a conflict (FEAT-006, C-001).
        """
        refusal: ProblemException | None = None
        result: ActionModel | None = None
        async with self._database.unit_of_work() as uow:
            action = await repository.get_action(
                uow.session, owner_user_id=owner_user_id, action_id=action_id
            )
            if action is None:
                raise ProblemException(status=404, detail="The action was not found.")
            _require_undoable(action)
            grant = await self._grant_for(action, owner_user_id)
            if grant is None or grant.status is not ConnectionStatus.ACTIVE:
                refusal = ProblemException(status=409, detail=_RECONNECT)
            else:
                outcome = await self._attempt_undo(action, grant)
                if outcome.status == "undone":
                    action.status = ActionStatus.UNDONE
                    await self._record(
                        uow.session,
                        action,
                        owner_user_id=owner_user_id,
                        action_name="undo_action",
                        reason="Reversed the action at its provider.",
                    )
                    result = action_model(action)
                else:
                    if outcome.failure_code == "not_refundable":
                        action.reversible = False
                        detail = _NOT_REFUNDABLE
                    else:
                        detail = _REFUND_REJECTED
                    await self._record(
                        uow.session,
                        action,
                        owner_user_id=owner_user_id,
                        action_name="undo_action",
                        reason=(
                            "The reversal was refused: "
                            f"{outcome.failure_code or 'unknown'}."
                        ),
                    )
                    refusal = ProblemException(status=409, detail=detail)

        if refusal is not None:
            raise refusal
        assert result is not None
        self._analytics.action_undone(result)
        return result

    async def _attempt_undo(
        self, action: Action, grant: ConnectionGrantView
    ) -> UndoResultModel:
        """Call the connector's reversal path, mapping an outage to a conflict."""
        request = UndoRequestModel(
            connectionId=grant.id,
            category=action.category,
            targetService=action.target_service,
            externalReference=action.external_reference or "",
            idempotencyKey=undo_idempotency_key(action),
        )
        try:
            return await self._retrying(
                lambda: self._connector.undo(action.id, request)
            )
        except ConnectorUnavailable as exc:
            raise ProblemException(status=503, detail=_PROVIDER_FAILED) from exc
        except ConnectorProblem as problem:
            if problem.status == 429 or problem.code in _UNREACHABLE_PROBLEMS:
                raise ProblemException(status=503, detail=_PROVIDER_FAILED) from problem
            if (
                problem.code in _GRANT_GONE_PROBLEMS
                or problem.code in _GRANT_UNUSABLE_PROBLEMS
            ):
                raise ProblemException(status=409, detail=_RECONNECT) from problem
            if problem.code == "not_refundable":
                action.reversible = False
                return UndoResultModel(
                    status="failed",
                    failureCode="not_refundable",
                    failure_reason=_NOT_REFUNDABLE,
                )
            raise ProblemException(status=409, detail=_REFUND_REJECTED) from problem

    # -- Stripe authentication handoff -------------------------------------

    async def authentication(
        self, *, owner_user_id: str, action_id: str
    ) -> ActionAuthentication:
        """Return the Stripe-hosted step for a purchase waiting on authentication.

        The URL is a capability secret: it is returned to the owner's client and
        stored nowhere (NFR-040, C-001). A repeated call may return a fresh step
        and never charges.
        """
        async with self._database.unit_of_work() as uow:
            action = await repository.get_action(
                uow.session, owner_user_id=owner_user_id, action_id=action_id
            )
            if action is None:
                raise ProblemException(status=404, detail="The action was not found.")
            if (
                action.status is not ActionStatus.AUTHENTICATING
                or action.category is not ActionClass.PURCHASE
                or action.external_reference is None
            ):
                raise ProblemException(status=409, detail=_NOT_AUTHENTICATING)
            grant = await self._grant_for(action, owner_user_id)
            if grant is None or grant.status is not ConnectionStatus.ACTIVE:
                raise ProblemException(status=403, detail=_AUTHENTICATION_REVOKED)
            try:
                handoff = await self._connector.authentication(
                    action.id,
                    AuthenticationRequestModel(
                        connectionId=grant.id,
                        externalReference=action.external_reference,
                    ),
                )
            except ConnectorUnavailable as exc:
                raise ProblemException(
                    status=503, detail=_AUTHENTICATION_SETTLED
                ) from exc
            except ConnectorProblem as problem:
                if problem.code == "not_authenticating":
                    raise ProblemException(
                        status=409, detail=_AUTHENTICATION_SETTLED
                    ) from problem
                if problem.status >= 500:
                    raise ProblemException(
                        status=503, detail=_AUTHENTICATION_SETTLED
                    ) from problem
                raise ProblemException(
                    status=403, detail=_AUTHENTICATION_REVOKED
                ) from problem
        return ActionAuthentication(
            authenticationUrl=handoff.authentication_url,
            expiresAt=_as_utc(handoff.expires_at),
        )

    # -- Provider lifecycle events ----------------------------------------

    async def apply_provider_event(self, event: ProviderEventModel) -> bool:
        """Settle an action from the connector's verified lifecycle event.

        Only a provider's own confirmation may complete a challenged purchase;
        an abandoned or expired challenge ends failed with no charge. A refund
        confirmation ends undone. A repeated event changes nothing, and an event
        that names no action this executor started is ignored (C-006, NFR-040).

        The connector has already applied grant state before it returns the
        event, so an ``authorization_granted`` is recorded as EVT-020 here and
        settles no action. Every other settled event emits its taxonomy event
        after the unit of work commits.
        """
        if event.kind == "authorization_granted":
            self._analytics.connection_linked(event.provider)
            return False
        if event.external_reference is None:
            return False
        settled = (
            event.kind in _SETTLED_EXECUTED
            or event.kind in _SETTLED_FAILED
            or event.kind in _SETTLED_UNDONE
        )
        if not settled:
            return False
        now = self._clock()
        applied: Action | None = None
        outcome: ActionStatus | None = None
        async with self._database.unit_of_work() as uow:
            action = await repository.get_action_by_external_reference(
                uow.session, external_reference=event.external_reference
            )
            if action is None:
                return False
            if event.kind in _SETTLED_EXECUTED:
                if action.status is not ActionStatus.AUTHENTICATING:
                    return False
                action.status = ActionStatus.EXECUTED
                action.failure_reason = None
                action.reversible = True
                action.executed_at = _event_time(event, now=now)
                await self._record(
                    uow.session,
                    action,
                    owner_user_id=action.owner_user_id,
                    action_name="execute_action",
                    reason="Stripe confirmed the payment.",
                )
                outcome = ActionStatus.EXECUTED
            elif event.kind in _SETTLED_FAILED:
                if action.status is not ActionStatus.AUTHENTICATING:
                    return False
                action.status = ActionStatus.FAILED
                action.failure_reason = _PROVIDER_FAILURE_REASONS.get(
                    event.kind, _DEFAULT_FAILURE_REASON
                )
                action.reversible = False
                action.executed_at = None
                await self._record(
                    uow.session,
                    action,
                    owner_user_id=action.owner_user_id,
                    action_name="execute_action",
                    reason="The authentication step ended without a charge.",
                )
                outcome = ActionStatus.FAILED
            else:
                if action.status is not ActionStatus.EXECUTED:
                    return False
                action.status = ActionStatus.UNDONE
                action.failure_reason = None
                await self._record(
                    uow.session,
                    action,
                    owner_user_id=action.owner_user_id,
                    action_name="undo_action",
                    reason="Stripe confirmed the refund.",
                )
                outcome = ActionStatus.UNDONE
            applied = action

        assert applied is not None and outcome is not None
        if outcome is ActionStatus.EXECUTED:
            self._analytics.action_executed(applied)
        elif outcome is ActionStatus.FAILED:
            await self._record_outcome(action_model(applied))
        else:
            self._analytics.action_undone(applied)
        return True

    async def _record_outcome(self, result: ActionModel) -> None:
        """Emit the execution event and the owner notice a typed outcome raises.

        A completed action emits EVT-017; a failure emits EVT-018 and notifies
        the owner; a challenged purchase asks the owner to finish the Stripe step
        and emits no event until the provider confirms it (FEAT-006, NFR-004).
        """
        if result.status is ActionStatus.EXECUTED:
            self._analytics.action_executed(result)
        elif result.status is ActionStatus.FAILED:
            self._analytics.action_failed(result)
            if self._notifier is not None:
                await self._notifier.execution_failed(
                    owner_user_id=result.ownerUserId,
                    action_id=result.id,
                )
        elif result.status is ActionStatus.AUTHENTICATING:
            if self._notifier is not None:
                await self._notifier.authentication_required(
                    owner_user_id=result.ownerUserId,
                    action_id=result.id,
                )

    # -- Shared helpers ----------------------------------------------------

    async def _grant_for(
        self, action: Action, owner_user_id: str
    ) -> ConnectionGrantView | None:
        if action.target_service is TargetService.NONE:
            return None
        return await self._connections.latest_grant_for(
            owner_user_id=owner_user_id, target_service=action.target_service
        )

    async def _retrying(self, call: Callable[[], Awaitable[T]]) -> T:
        """Run one connector call, retrying at most twice as FEAT-006 states."""
        attempt = 0
        while True:
            attempt += 1
            try:
                return await call()
            except ConnectorProblem as problem:
                if problem.status != 429 or attempt >= _MAX_CONNECTOR_ATTEMPTS:
                    raise
                delay = problem.retry_after
                if delay is not None and delay > _MAX_RETRY_AFTER_SECONDS:
                    raise
                await self._sleep(
                    float(delay)
                    if delay is not None
                    else _BACKOFF_SECONDS[min(attempt - 1, len(_BACKOFF_SECONDS) - 1)]
                )
            except ConnectorUnavailable:
                if attempt >= _MAX_CONNECTOR_ATTEMPTS:
                    raise
                await self._sleep(
                    _BACKOFF_SECONDS[min(attempt - 1, len(_BACKOFF_SECONDS) - 1)]
                )

    async def _record(
        self,
        session: AsyncSession,
        action: Action,
        *,
        owner_user_id: str,
        action_name: str,
        reason: str,
    ) -> None:
        """Append the execution's audit entry in the status change's transaction."""
        await audit_service.record(
            session,
            AuditEntry(
                actor_id=owner_user_id,
                actor_role=ActorRole.USER,
                action=action_name,
                target_type=AuditTargetType.ACTION,
                target_id=action.id,
                reason=reason[:_MAX_AUDIT_REASON_LENGTH],
            ),
        )


class _GrantGone(Exception):
    """The connector proved the grant is revoked or unknown."""


class _GrantUnusable(Exception):
    """The grant is in the reconnect state or lacks the scope the action needs."""


class _RetryLater(Exception):
    """A concurrent attempt with this idempotency key is still in progress."""


def _require_executable_state(action: Action) -> None:
    """Refuse anything that cannot start a first execution attempt.

    A proposed (allowed) or approved action may execute. An authenticating,
    executed, failed, denied, cancelled, or undone action cannot: a retry with
    the same client key replays the recorded response instead, and a challenge is
    resumed through the authentication route (C-001, FEAT-006).
    """
    if action.status is ActionStatus.AUTHENTICATING:
        raise ProblemException(status=409, detail=_AUTHENTICATING)
    if action.status not in (ActionStatus.PROPOSED, ActionStatus.APPROVED):
        raise ProblemException(status=409, detail=_NOT_EXECUTABLE)


def _require_plan_in_force(action: Action) -> None:
    """Prove the in-force plan is the immutable version that was decided.

    Every plan change appends a version. When the action's current description,
    parameters, or cost differs from the last snapshot, the row no longer
    describes the plan the owner decided — a changed merchant total is exactly
    this case — so nothing is executed and a fresh approval is required
    (FEAT-006, FEAT-007).
    """
    if not action.versions:
        raise ProblemException(status=409, detail=_PLAN_CHANGED)
    latest = action.versions[-1]
    if (
        latest.get("description") != action.description
        or latest.get("parameters") != action.parameters
        or latest.get("costCents") != action.cost_cents
    ):
        raise ProblemException(status=409, detail=_PLAN_CHANGED)


def _require_decision_holds(action: Action, approval: Approval | None) -> None:
    """Refuse an approval that is missing or no longer bound to the action.

    An approved action must still carry its single-use approval; a proposed
    action must not carry an approved one, because that row would describe two
    different decisions (FEAT-007, C-001).
    """
    status = None if approval is None else approval.status
    if action.status is ActionStatus.APPROVED:
        if status is not ApprovalStatus.APPROVED:
            raise ProblemException(status=409, detail=_APPROVAL_MISSING)
    elif status is ApprovalStatus.APPROVED:
        raise ProblemException(status=409, detail=_PLAN_CHANGED)


def _validated_plan(action: Action) -> dict[str, object]:
    """Re-validate the in-force parameters against their category before the call.

    C-001 requires a plan whose parameters do not match its category to be
    rejected before any provider call, and a purchase amount to equal its cost.
    """
    try:
        parameters = validate_parameters(action.category, action.parameters)
    except ValidationError as exc:
        raise ProblemException(status=409, detail=_INVALID_PLAN) from exc
    if action.category is ActionClass.PURCHASE:
        if parameters.get("amountCents") != action.cost_cents:
            raise ProblemException(status=409, detail=_PLAN_CHANGED)
        if action.target_service is not TargetService.STRIPE:
            raise ProblemException(status=409, detail=_INVALID_PLAN)
    return parameters


def _consent_withdrawn(context: ThreadExecutionContext) -> bool:
    """A shadow thread with no standing recipient consent cannot act."""
    if not context.shadow_thread:
        return False
    return context.shadow_consent not in (
        ShadowConsent.ONE_TIME,
        ShadowConsent.PERSISTENT,
    )


def _grant_refusal(grant: ConnectionGrantView | None) -> ProblemException | None:
    """Return the reconnect refusal for a paused grant, or ``None`` when active.

    An expired or invalidated grant pauses the action and asks for a reconnect;
    a revoked grant is handled by the caller as a cancellation (FEAT-006).
    """
    if grant is None or grant.status is ConnectionStatus.ERROR:
        return ProblemException(status=403, detail=_RECONNECT)
    if grant.status is ConnectionStatus.REVOKED:
        return ProblemException(status=403, detail=_CONNECTION_REVOKED)
    return None


def _grant_is_revoked(grant: ConnectionGrantView | None) -> bool:
    return grant is not None and grant.status is ConnectionStatus.REVOKED


def _cancel(action: Action) -> None:
    """Cancel before any provider call; a cancelled action carries no failure."""
    action.status = ActionStatus.CANCELLED
    action.failure_reason = None
    action.executed_at = None


def _apply_execution_result(
    action: Action, outcome: ExecutionResultModel, *, now: datetime
) -> None:
    """Record the connector's typed outcome on the action (C-001, C-006).

    Only a failed outcome carries a reason, and it is the product's own mapping
    of the typed failure class. The connector's transport-only text is dropped so
    no provider body can be stored (FEAT-006, C-001 revision 12).
    """
    if outcome.status == "executed":
        action.status = ActionStatus.EXECUTED
        action.external_reference = outcome.external_reference
        action.failure_reason = None
        action.reversible = outcome.reversible
        action.executed_at = now
        return
    if outcome.status == "authenticating":
        # The payment reference is recorded; the handoff URL is never stored.
        action.status = ActionStatus.AUTHENTICATING
        action.external_reference = outcome.external_reference
        action.failure_reason = None
        action.reversible = False
        action.executed_at = None
        return
    action.status = ActionStatus.FAILED
    action.external_reference = outcome.external_reference
    action.failure_reason = failure_reason_for(outcome.failure_code)
    action.reversible = False
    action.executed_at = None


def _failed(code: str) -> ExecutionResultModel:
    return ExecutionResultModel(
        status="failed",
        reversible=False,
        failureCode=code,
        failure_reason=failure_reason_for(code),
    )


def failure_reason_for(code: str | None) -> str:
    """Return the product's plain-language reason for one typed failure class."""
    if code is None:
        return _DEFAULT_FAILURE_REASON
    return _FAILURE_REASONS.get(code, _DEFAULT_FAILURE_REASON)


def _execution_reason(outcome: ExecutionResultModel) -> str:
    if outcome.status == "executed":
        return "Executed the action through the connected account."
    if outcome.status == "authenticating":
        return (
            "The payment is waiting on the owner's authentication step; "
            "nothing is charged yet."
        )
    return f"The action failed: {failure_reason_for(outcome.failure_code)}"


def _require_undoable(action: Action) -> None:
    """Only an executed, reversible action with a provider reference can be reversed."""
    if action.status is ActionStatus.UNDONE:
        raise ProblemException(status=409, detail=_NOT_UNDOABLE)
    if (
        action.status is not ActionStatus.EXECUTED
        or not action.reversible
        or action.external_reference is None
        or action.target_service is TargetService.NONE
    ):
        raise ProblemException(status=409, detail=_NOT_UNDOABLE)


def _event_time(event: ProviderEventModel, *, now: datetime) -> datetime:
    """The confirmation time, never later than the executor's own clock."""
    occurred = _as_utc(event.occurred_at)
    return occurred if occurred <= now else now


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


__all__ = [
    "ActionExecutionService",
    "ConnectionGrantView",
    "ConnectionGrants",
    "ConnectorExecution",
    "execution_idempotency_key",
    "undo_idempotency_key",
]