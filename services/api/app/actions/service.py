"""Action proposals, approvals, decisions, and expiry (FEAT-007; C-001).

FEAT-007's Phase 1 slice stops before execution: a shadow proposal is recorded as
an Action, and when policy returns ``ask`` the module records an Approval with the
expiry the matching rule sets. The owner lists approvals, approves, or denies one;
the first decision wins, a decision at or after the expiry is refused, and a
pending approval is re-evaluated against the current rules and the thread's
friendship and group scope before a decision is recorded, so a policy change can
withdraw it. No connector call and no execution happen here (FEAT-006 and
execution arrive in Phase 2).

Analytics fire only after the unit of work commits, so a failed write never
reports an event. The service owns the transaction boundary; the router never
commits.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.actions import repository
from app.actions.events import ActionAnalytics
from app.actions.models import Action, Approval
from app.actions.pagination import decode_cursor, encode_cursor
from app.actions.schemas import (
    ActionModel,
    ActionPage,
    ApprovalDecision,
    ApprovalListItem,
    ApprovalModel,
    ApprovalPage,
    DecideApprovalRequest,
)
from app.actions.scope import NoThreadPolicyScope, ThreadPolicyScope
from app.audit import service as audit_service
from app.audit.schemas import AuditEntry
from app.errors import ProblemException
from app.persistence.database import Database
from app.persistence.models._common import new_identifier, utcnow
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    ActorRole,
    ApprovalStatus,
    AuditTargetType,
    PolicyDecision,
    RiskLevel,
    TargetService,
)
from app.policy.defaults import DEFAULT_APPROVAL_WINDOW_MINUTES
from app.policy.resolver import PolicyResolution, ResolutionScope
from app.policy.service import PolicyService

# The C-003 proposal uses the Action entity's category vocabulary; a policy rule
# is keyed by the PolicyRule vocabulary (schema.md).
_POLICY_CATEGORY: dict[ActionClass, ActionCategory] = {
    ActionClass.MESSAGING: ActionCategory.MESSAGING,
    ActionClass.SCHEDULING: ActionCategory.SCHEDULING,
    ActionClass.PURCHASE: ActionCategory.PURCHASES,
    ActionClass.DATA_SHARE: ActionCategory.DATA_SHARING,
}

_DECISION_TO_ACTION: dict[str, ActionStatus] = {
    "approved": ActionStatus.APPROVED,
    "denied": ActionStatus.DENIED,
}

_EXPIRED_DETAIL = (
    "This approval has expired. Ask the shadow for a fresh request to try again."
)
_WITHDRAWN_DETAIL = (
    "Policy changed after this action was proposed, so the approval was withdrawn."
)
_UNCHANGED_EDITS_DETAIL = (
    "An edit must change the plan text or the amount before it can be approved."
)
_AUDIT_REASON_MAX_LENGTH = 500


class PolicyEvaluator(Protocol):
    """The policy service surface an action proposal needs (FEAT-005)."""

    async def resolve_for_user(
        self,
        user_id: str,
        *,
        action_category: ActionCategory,
        scope: ResolutionScope | None = None,
        spend_cents: int | None = None,
        now: datetime | None = None,
    ) -> PolicyResolution: ...


@dataclass(frozen=True)
class ActionProposalInput:
    """The proposal a shadow turn produces, before any Action row exists.

    ``scope`` is the friendship and friend-group context the Policy Engine
    evaluates; the conversation path supplies it from the thread (C-005).
    ``idempotency_key`` lets that path supply the C-003 turn key, so a replayed
    turn returns the first Action even when the runtime words the plan anew.
    """

    thread_id: str
    owner_user_id: str
    actor_shadow_id: str
    category: ActionClass
    target_service: TargetService
    description: str
    risk_level: RiskLevel
    reversible: bool
    cost_cents: int
    scope: ResolutionScope | None = None
    idempotency_key: str | None = None


@dataclass(frozen=True)
class ProposalResult:
    """The recorded proposal and the approval it may need."""

    action: ActionModel
    approval: ApprovalModel | None
    approval_required: bool


@dataclass(frozen=True)
class _Decided:
    """The local result of a decision, emitted after the transaction commits."""

    approval: Approval
    action: Action
    approved: bool
    previous_action: ActionModel | None


def proposal_idempotency_key(proposal: ActionProposalInput) -> str:
    """Derive the unique action key from the thread, owner, and plan.

    Architecture: the Action Executor derives its key from the thread, the owner,
    and the action plan hash. The same proposal replayed by the runtime therefore
    returns the first Action instead of creating a second one.
    """
    plan = {
        "threadId": proposal.thread_id,
        "ownerUserId": proposal.owner_user_id,
        "actorShadowId": proposal.actor_shadow_id,
        "category": proposal.category.value,
        "targetService": proposal.target_service.value,
        "description": proposal.description,
        "riskLevel": proposal.risk_level.value,
        "reversible": proposal.reversible,
        "costCents": proposal.cost_cents,
    }
    digest = hashlib.sha256(
        json.dumps(plan, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return f"{proposal.thread_id}:{proposal.owner_user_id}:{digest}"


class ActionService:
    """Record proposals, read the action log, and decide approvals."""

    def __init__(
        self,
        *,
        database: Database,
        policy: PolicyEvaluator | None = None,
        analytics: ActionAnalytics | None = None,
        clock: Callable[[], datetime] = utcnow,
        thread_scope: ThreadPolicyScope | None = None,
    ) -> None:
        self._database = database
        self._policy = policy
        self._analytics = analytics or ActionAnalytics()
        self._clock = clock
        self._thread_scope = thread_scope or NoThreadPolicyScope()

    # -- Proposals ---------------------------------------------------------

    async def propose(self, proposal: ActionProposalInput) -> ProposalResult:
        """Record a shadow proposal and, when policy asks, its Approval.

        A blocked proposal is recorded as ``denied`` and gets no approval. An
        allowed proposal is recorded without an approval; execution is Phase 2.
        A high-risk proposal requires approval even when the rule allows it, as
        FEAT-007 describes. A replayed proposal returns the first Action; the
        conversation path pins the key to the C-003 turn so a replayed turn is
        recognised even when its plan is worded differently.
        """
        now = self._clock()
        key = proposal.idempotency_key or proposal_idempotency_key(proposal)
        created: Action | None = None
        approval_row: Approval | None = None
        async with self._database.unit_of_work() as uow:
            existing = await repository.get_action_by_idempotency_key(uow.session, key)
            if existing is not None:
                action = existing
                approval_row = await repository.get_approval_for_action(
                    uow.session, existing.id
                )
            else:
                policy = self._policy or PolicyService.for_session(uow.session)
                resolution = await policy.resolve_for_user(
                    proposal.owner_user_id,
                    action_category=_POLICY_CATEGORY[proposal.category],
                    scope=proposal.scope,
                    spend_cents=proposal.cost_cents,
                    now=now,
                )
                requires_approval, window = _approval_requirement(
                    resolution, proposal.risk_level
                )
                status = (
                    ActionStatus.DENIED
                    if resolution.decision is PolicyDecision.BLOCK
                    else ActionStatus.PROPOSED
                )
                action = await repository.add_action(
                    uow.session,
                    id=new_identifier(),
                    thread_id=proposal.thread_id,
                    actor_shadow_id=proposal.actor_shadow_id,
                    owner_user_id=proposal.owner_user_id,
                    category=proposal.category,
                    target_service=proposal.target_service,
                    description=proposal.description,
                    risk_level=proposal.risk_level,
                    status=status,
                    reversible=proposal.reversible,
                    cost_cents=proposal.cost_cents,
                    external_reference=None,
                    idempotency_key=key,
                    created_at=now,
                    executed_at=None,
                )
                if requires_approval and window is not None:
                    approval_row = await repository.add_approval(
                        uow.session,
                        id=new_identifier(),
                        action_id=action.id,
                        owner_user_id=proposal.owner_user_id,
                        status=ApprovalStatus.PENDING,
                        note=None,
                        created_at=now,
                        expires_at=now + timedelta(minutes=window),
                        decided_at=None,
                    )
                created = action

            action_model = _action_model(action)
            approval_model = (
                None if approval_row is None else _approval_model(approval_row)
            )

        if created is not None:
            self._analytics.action_proposed(created)
        return ProposalResult(
            action=action_model,
            approval=approval_model,
            approval_required=approval_model is not None,
        )

    # -- Action log --------------------------------------------------------

    async def list_actions(
        self,
        *,
        owner_user_id: str,
        statuses: Sequence[ActionStatus] | None = None,
        category: ActionClass | None = None,
        from_at: datetime | None = None,
        to_at: datetime | None = None,
        cursor: str | None = None,
        limit: int = 50,
    ) -> ActionPage:
        """Return the owner's action log as a cursor page, newest first."""
        _cursor_or_bad_request(cursor)
        async with self._database.unit_of_work() as uow:
            rows = await repository.list_actions(
                uow.session,
                owner_user_id=owner_user_id,
                statuses=statuses,
                category=category,
                from_at=from_at,
                to_at=to_at,
                cursor=cursor,
                limit=limit,
            )
            page_rows = rows[:limit]
            next_cursor = _next_cursor(page_rows, limit, rows)
        return ActionPage(
            items=[_action_model(row) for row in page_rows], nextCursor=next_cursor
        )

    async def get_action(self, *, owner_user_id: str, action_id: str) -> ActionModel:
        """Read one owned action, or answer 404."""
        async with self._database.unit_of_work() as uow:
            action = await repository.get_action(
                uow.session, owner_user_id=owner_user_id, action_id=action_id
            )
            if action is None:
                raise ProblemException(status=404, detail="The action was not found.")
            return _action_model(action)

    # -- Approvals ---------------------------------------------------------

    async def list_approvals(
        self,
        *,
        owner_user_id: str,
        status: ApprovalStatus | None = None,
        action_id: str | None = None,
        cursor: str | None = None,
        limit: int = 50,
    ) -> ApprovalPage:
        """Return approvals with their actions, expiring lapsed requests first.

        The expiry sweep runs in the same unit of work as the read, so a request
        whose window has passed is reported as ``expired`` exactly at its stated
        time and a ``pending`` filter only returns still-decidable requests.
        """
        _cursor_or_bad_request(cursor)
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            await repository.expire_due(uow.session, now=now)
            rows = await repository.list_approvals(
                uow.session,
                owner_user_id=owner_user_id,
                status=status,
                action_id=action_id,
                cursor=cursor,
                limit=limit,
            )
            page_rows = rows[:limit]
            next_cursor = _next_cursor([approval for approval, _ in page_rows], limit, rows)
        return ApprovalPage(
            items=[
                ApprovalListItem(
                    approval=_approval_model(approval),
                    action=_action_model(action),
                )
                for approval, action in page_rows
            ],
            nextCursor=next_cursor,
        )

    async def decide_approval(
        self,
        *,
        owner_user_id: str,
        approval_id: str,
        payload: DecideApprovalRequest,
    ) -> ApprovalDecision:
        """Record the owner's decision against the approval's expiry.

        The first decision wins: a decided approval returns its current result and
        is never changed. A decision at or after ``expiresAt`` is refused with 409
        and the approval is reported as expired. A pending approval is
        re-evaluated against the current rules first, so a rule change to ``block``
        withdraws it instead of letting a stale approval through. The proposal's
        friendship and group scope is resolved from the thread again, so a rule
        scoped to the relationship or a friend group takes part in that
        re-evaluation (FEAT-005). An approved
        decision may carry edits to the action's plan text or amount; the edited
        values replace the proposed ones, the decision response carries the
        proposed action, and both versions reach the append-only audit log
        (FEAT-007 AC3, C-001 revision 5).
        """
        now = self._clock()
        decided: _Decided | None = None
        refusal: str | None = None
        async with self._database.unit_of_work() as uow:
            row = await repository.get_approval_with_action(
                uow.session, owner_user_id=owner_user_id, approval_id=approval_id
            )
            if row is None:
                raise ProblemException(status=404, detail="The approval was not found.")
            approval, action = row

            if approval.status in (ApprovalStatus.APPROVED, ApprovalStatus.DENIED):
                return ApprovalDecision(
                    approval=_approval_model(approval),
                    action=_action_model(action),
                )
            if approval.status is ApprovalStatus.EXPIRED:
                refusal = _EXPIRED_DETAIL
            elif _as_utc(approval.expires_at) <= now:
                approval.status = ApprovalStatus.EXPIRED
                refusal = _EXPIRED_DETAIL
            else:
                (
                    previous_action,
                    edited_description,
                    edited_cost,
                ) = _edited_values(action, payload)
                policy = self._policy or PolicyService.for_session(uow.session)
                scope = await self._thread_scope.resolve(
                    thread_id=action.thread_id, owner_user_id=owner_user_id
                )
                resolution = await policy.resolve_for_user(
                    owner_user_id,
                    action_category=_POLICY_CATEGORY[action.category],
                    scope=scope,
                    spend_cents=edited_cost,
                    now=now,
                )
                if resolution.decision is PolicyDecision.BLOCK:
                    approval.status = ApprovalStatus.EXPIRED
                    action.status = ActionStatus.DENIED
                    refusal = _WITHDRAWN_DETAIL
                else:
                    if previous_action is not None:
                        action.description = edited_description
                        action.cost_cents = edited_cost
                    new_status = _DECISION_TO_ACTION[payload.status]
                    approval.status = (
                        ApprovalStatus.APPROVED
                        if new_status is ActionStatus.APPROVED
                        else ApprovalStatus.DENIED
                    )
                    approval.note = payload.note
                    approval.decided_at = now
                    action.status = new_status
                    await self._record_decision(
                        uow.session,
                        owner_user_id=owner_user_id,
                        approval=approval,
                        action=action,
                        previous_action=previous_action,
                        note=payload.note,
                    )
                    decided = _Decided(
                        approval=approval,
                        action=action,
                        approved=new_status is ActionStatus.APPROVED,
                        previous_action=previous_action,
                    )

        if refusal is not None:
            raise ProblemException(status=409, detail=refusal)
        assert decided is not None
        if decided.approved:
            self._analytics.action_approved(decided.action)
        else:
            self._analytics.action_denied(decided.action)
        return ApprovalDecision(
            approval=_approval_model(decided.approval),
            action=_action_model(decided.action),
            previousAction=decided.previous_action,
        )

    async def _record_decision(
        self,
        session: AsyncSession,
        *,
        owner_user_id: str,
        approval: Approval,
        action: Action,
        previous_action: ActionModel | None,
        note: str | None,
    ) -> None:
        """Append the decision and, when edited, the proposed version to audit.

        The audit store is the append-only record of a delegated action
        (NFR-021). An edit writes a second entry that keeps the proposed plan
        text and amount beside the approved action (FEAT-007 AC3).
        """
        entry = AuditEntry(
            actor_id=owner_user_id,
            actor_role=ActorRole.USER,
            action=(
                "approve_action"
                if approval.status is ApprovalStatus.APPROVED
                else "deny_action"
            ),
            target_type=AuditTargetType.ACTION,
            target_id=action.id,
            reason=_decision_reason(note, approval.status),
        )
        await audit_service.record(session, entry)
        if previous_action is not None:
            await audit_service.record(
                session,
                AuditEntry(
                    actor_id=owner_user_id,
                    actor_role=ActorRole.USER,
                    action="edit_action",
                    target_type=AuditTargetType.ACTION,
                    target_id=action.id,
                    reason=_edit_reason(previous_action, action),
                ),
            )

    async def expire_due(self) -> int:
        """Expire every pending approval whose window has passed."""
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            return await repository.expire_due(uow.session, now=now)


class ActionApprovalReader:
    """The conversations module's answer for which threads wait on the owner.

    ``ThreadListItem.waitingForOwner`` reads through this port instead of the
    conversation repository, so the action tables stay owned by this module.
    """

    def __init__(self, database: Database) -> None:
        self._database = database

    async def pending_thread_ids(
        self, thread_ids: Sequence[str], *, now: datetime
    ) -> set[str]:
        async with self._database.session() as session:
            return await repository.pending_thread_ids(session, thread_ids, now=now)


class ActionProposalRecorder:
    """The conversations module's write for one C-003 action proposal.

    A conversation turn never touches the action tables; it asks this port, which
    builds the proposal with the thread's C-005 policy scope and records it
    through the action service. Policy, the approval window, and the replay guard
    stay in this module (FEAT-004 AC3, FEAT-007).
    """

    def __init__(self, service: ActionService) -> None:
        self._service = service

    async def record(
        self,
        *,
        thread_id: str,
        owner_user_id: str,
        actor_shadow_id: str,
        turn_key: str,
        category: ActionClass,
        target_service: TargetService,
        description: str,
        risk_level: RiskLevel,
        reversible: bool,
        cost_cents: int,
        relationship_id: str | None,
        group_ids: Sequence[str],
    ) -> None:
        scope = (
            ResolutionScope(
                relationship_id=relationship_id, group_ids=frozenset(group_ids)
            )
            if relationship_id is not None or group_ids
            else None
        )
        await self._service.propose(
            ActionProposalInput(
                thread_id=thread_id,
                owner_user_id=owner_user_id,
                actor_shadow_id=actor_shadow_id,
                category=category,
                target_service=target_service,
                description=description,
                risk_level=risk_level,
                reversible=reversible,
                cost_cents=cost_cents,
                scope=scope,
                idempotency_key=turn_key,
            )
        )


def _approval_requirement(
    resolution: PolicyResolution, risk_level: RiskLevel
) -> tuple[bool, int | None]:
    """Return whether the proposal needs approval and the window to apply.

    FEAT-007 creates an approval when policy returns ``ask`` or the action is high
    risk. A block never creates one; an allowed low- or medium-risk action runs
    without a decision in Phase 2.
    """
    if resolution.decision is PolicyDecision.BLOCK:
        return False, None
    if resolution.decision is PolicyDecision.ASK or risk_level is RiskLevel.HIGH:
        window = resolution.approval_window_minutes or DEFAULT_APPROVAL_WINDOW_MINUTES
        return True, window
    return False, None


def _edited_values(
    action: Action, payload: DecideApprovalRequest
) -> tuple[ActionModel | None, str, int]:
    """Return the proposed action and the values an approved edit would set.

    An edit that supplies no field, or repeats every proposed value, is refused
    with 422 and leaves the approval pending (C-001 revision 5). The returned
    description and cost are the values policy is re-evaluated with; the action
    row changes only after that decision allows it.
    """
    edits = payload.edits
    if edits is None:
        return None, action.description, action.cost_cents
    description = action.description if edits.description is None else edits.description
    cost_cents = action.cost_cents if edits.costCents is None else edits.costCents
    if description == action.description and cost_cents == action.cost_cents:
        raise ProblemException(status=422, detail=_UNCHANGED_EDITS_DETAIL)
    return _action_model(action), description, cost_cents


def _decision_reason(note: str | None, status: ApprovalStatus) -> str:
    """The audit reason for one owner decision; the note wins when supplied.

    The audit schema rejects a blank reason, so a note that is only whitespace
    falls back to the decision's default text instead of blocking the decision.
    """
    if note is not None and note.strip():
        return note.strip()
    if status is ApprovalStatus.APPROVED:
        return "The owner approved the action."
    return "The owner denied the action."


def _edit_reason(previous: ActionModel, action: Action) -> str:
    """Describe the proposed and approved versions for the append-only audit."""
    reason = (
        "Plan edited before approval. "
        f"Proposed: {previous.description} at {previous.costCents} cents. "
        f"Approved: {action.description} at {action.cost_cents} cents."
    )
    if len(reason) <= _AUDIT_REASON_MAX_LENGTH:
        return reason
    return reason[: _AUDIT_REASON_MAX_LENGTH - 3] + "..."


def _action_model(action: Action) -> ActionModel:
    return ActionModel(
        id=action.id,
        threadId=action.thread_id,
        actorShadowId=action.actor_shadow_id,
        ownerUserId=action.owner_user_id,
        category=action.category,
        targetService=action.target_service,
        description=action.description,
        riskLevel=action.risk_level,
        status=action.status,
        reversible=action.reversible,
        costCents=action.cost_cents,
        externalReference=action.external_reference,
        createdAt=_as_utc(action.created_at),
        executedAt=None if action.executed_at is None else _as_utc(action.executed_at),
    )


def _approval_model(approval: Approval) -> ApprovalModel:
    return ApprovalModel(
        id=approval.id,
        actionId=approval.action_id,
        ownerUserId=approval.owner_user_id,
        status=approval.status,
        note=approval.note,
        createdAt=_as_utc(approval.created_at),
        expiresAt=_as_utc(approval.expires_at),
        decidedAt=(
            None if approval.decided_at is None else _as_utc(approval.decided_at)
        ),
    )


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _next_cursor(rows: Sequence[object], limit: int, all_rows: Sequence[object]) -> str | None:
    """Return the cursor for the next page, or ``None`` on the last page."""
    if len(all_rows) <= limit or not rows:
        return None
    last = rows[-1]
    if isinstance(last, Approval):
        return encode_cursor(_as_utc(last.created_at), last.id)
    action = last
    assert isinstance(action, Action)
    return encode_cursor(_as_utc(action.created_at), action.id)


def _cursor_or_bad_request(cursor: str | None) -> None:
    if cursor is not None:
        try:
            decode_cursor(cursor)
        except ValueError as exc:
            raise ProblemException(status=400, detail="The cursor is not valid.") from exc


__all__ = [
    "ActionApprovalReader",
    "ActionProposalInput",
    "ActionProposalRecorder",
    "ActionService",
    "ProposalResult",
    "proposal_idempotency_key",
]
