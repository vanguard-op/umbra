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
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.actions import repository
from app.actions.events import ActionAnalytics
from app.actions.models import Action, Approval
from app.actions.notifications import ActionNotifier
from app.actions.pagination import decode_cursor, encode_cursor
from app.actions.schemas import (
    ActionModel,
    ActionPage,
    ActionVersionModel,
    ApprovalDecision,
    ApprovalListItem,
    ApprovalModel,
    ApprovalPage,
    DecideApprovalRequest,
    category_parameter_fields,
    validate_parameters,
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
POLICY_CATEGORY: dict[ActionClass, ActionCategory] = {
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
    "An edit must change the plan text or a category parameter before it can be approved."
)
_WRONG_CATEGORY_EDIT_DETAIL = (
    "The edit names a parameter this action's category does not carry."
)
_INVALID_EDIT_DETAIL = (
    "The edited parameters do not match what this action's category requires."
)
_INVALID_PLAN_DETAIL = (
    "The action parameters do not match what this action's category requires."
)
_PURCHASE_TARGET_DETAIL = (
    "A purchase action must target the connected Stripe service."
)
_PURCHASE_AMOUNT_DETAIL = (
    "A purchase amount must equal the cost shown to the owner."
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
    parameters: Mapping[str, object] | None = None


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
        "parameters": dict(proposal.parameters or {}),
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
        notifier: ActionNotifier | None = None,
        clock: Callable[[], datetime] = utcnow,
        thread_scope: ThreadPolicyScope | None = None,
    ) -> None:
        self._database = database
        self._policy = policy
        self._analytics = analytics or ActionAnalytics()
        self._notifier = notifier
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
        parameters, cost_cents = _plan_parameters(proposal)
        proposed_version = _version_snapshot(
            version_number=1,
            source="proposed",
            description=proposal.description,
            parameters=parameters,
            cost_cents=cost_cents,
            created_at=now,
        )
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
                    action_category=POLICY_CATEGORY[proposal.category],
                    scope=proposal.scope,
                    spend_cents=proposal.cost_cents,
                    now=now,
                )
                requires_approval, window = approval_requirement(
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
                    parameters=parameters,
                    risk_level=proposal.risk_level,
                    status=status,
                    reversible=proposal.reversible,
                    cost_cents=cost_cents,
                    external_reference=None,
                    versions=[proposed_version],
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

            proposed_action = action_model(action)
            approval_model = (
                None if approval_row is None else _approval_model(approval_row)
            )

        if created is not None:
            self._analytics.action_proposed(created)
            if approval_model is not None and self._notifier is not None:
                # The approval prompt is urgent and bypasses quiet hours
                # (NFR-004). A queue failure is recorded by the notifier and
                # never undoes the committed proposal (FEAT-007).
                await self._notifier.approval_requested(
                    owner_user_id=created.owner_user_id,
                    action_id=created.id,
                    approval_id=approval_model.id,
                )
        return ProposalResult(
            action=proposed_action,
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
            items=[action_model(row) for row in page_rows], nextCursor=next_cursor
        )

    async def get_action(self, *, owner_user_id: str, action_id: str) -> ActionModel:
        """Read one owned action, or answer 404."""
        async with self._database.unit_of_work() as uow:
            action = await repository.get_action(
                uow.session, owner_user_id=owner_user_id, action_id=action_id
            )
            if action is None:
                raise ProblemException(status=404, detail="The action was not found.")
            return action_model(action)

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
                    action=action_model(action),
                )
                for approval, action in page_rows
            ],
            nextCursor=next_cursor,
        )

    async def pending_decisions(
        self,
        thread_ids: Sequence[str],
        *,
        owner_user_id: str,
        now: datetime,
    ) -> list[repository.PendingDecisionSummary]:
        """Return the decision each named thread waits on, if one is live.

        One scoped read answers the conversation list: it expires lapsed requests
        in the same unit of work, then selects only the summary columns for this
        owner's pending approvals on these threads. No page of the approval
        history is walked. Rows arrive ordered by thread, expiry, and approval id,
        so the first row per thread is the earliest-expiring decision and a tie
        resolves on the identifier (C-001 revision 13, FEAT-007, Screen 7).
        """
        if not thread_ids:
            return []
        async with self._database.unit_of_work() as uow:
            await repository.expire_due(uow.session, now=now)
            rows = await repository.pending_decisions(
                uow.session, thread_ids, owner_user_id=owner_user_id, now=now
            )
        earliest: dict[str, repository.PendingDecisionSummary] = {}
        for row in rows:
            earliest.setdefault(row.thread_id, row)
        return list(earliest.values())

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
        re-evaluation (FEAT-005).

        An approved decision may carry an edit to the action's plan text or to the
        category parameters it carries. The merge is validated against the
        category's Action.parameters shape, the edited values replace the proposed
        ones, and an approved version is appended while the proposed version stays
        immutable. The approval is bound to the exact plan it showed, so a
        decision without an edit executes that plan unchanged (FEAT-007 AC3,
        FEAT-008, C-001 revision 11).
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
                    action=action_model(action),
                )
            if approval.status is ApprovalStatus.EXPIRED:
                refusal = _EXPIRED_DETAIL
            elif as_utc(approval.expires_at) <= now:
                approval.status = ApprovalStatus.EXPIRED
                refusal = _EXPIRED_DETAIL
            else:
                edited = _edited_values(action, payload)
                policy = self._policy or PolicyService.for_session(uow.session)
                scope = await self._thread_scope.resolve(
                    thread_id=action.thread_id, owner_user_id=owner_user_id
                )
                resolution = await policy.resolve_for_user(
                    owner_user_id,
                    action_category=POLICY_CATEGORY[action.category],
                    scope=scope,
                    spend_cents=edited.cost_cents,
                    now=now,
                )
                if resolution.decision is PolicyDecision.BLOCK:
                    approval.status = ApprovalStatus.EXPIRED
                    action.status = ActionStatus.DENIED
                    action.failure_reason = None
                    refusal = _WITHDRAWN_DETAIL
                else:
                    if edited.changed:
                        previous_description = action.description
                        previous_cost_cents = action.cost_cents
                        action.description = edited.description
                        action.parameters = edited.parameters
                        action.cost_cents = edited.cost_cents
                        action.versions = [
                            *action.versions,
                            _version_snapshot(
                                version_number=len(action.versions) + 1,
                                source="approved",
                                description=edited.description,
                                parameters=edited.parameters,
                                cost_cents=edited.cost_cents,
                                created_at=now,
                            ),
                        ]
                    else:
                        previous_description = action.description
                        previous_cost_cents = action.cost_cents
                    new_status = _DECISION_TO_ACTION[payload.status]
                    approval.status = (
                        ApprovalStatus.APPROVED
                        if new_status is ActionStatus.APPROVED
                        else ApprovalStatus.DENIED
                    )
                    approval.note = payload.note
                    approval.decided_at = now
                    action.status = new_status
                    # A decision never carries a failure; the reason belongs to
                    # a failed execution alone (C-001 revision 12).
                    action.failure_reason = None
                    await self._record_decision(
                        uow.session,
                        owner_user_id=owner_user_id,
                        approval=approval,
                        action=action,
                        edited=edited.changed,
                        previous_description=previous_description,
                        previous_cost_cents=previous_cost_cents,
                        note=payload.note,
                    )
                    decided = _Decided(
                        approval=approval,
                        action=action,
                        approved=new_status is ActionStatus.APPROVED,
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
            action=action_model(decided.action),
        )

    async def _record_decision(
        self,
        session: AsyncSession,
        *,
        owner_user_id: str,
        approval: Approval,
        action: Action,
        edited: bool,
        previous_description: str,
        previous_cost_cents: int,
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
        if edited:
            await audit_service.record(
                session,
                AuditEntry(
                    actor_id=owner_user_id,
                    actor_role=ActorRole.USER,
                    action="edit_action",
                    target_type=AuditTargetType.ACTION,
                    target_id=action.id,
                    reason=_edit_reason(
                        previous_description,
                        previous_cost_cents,
                        action.description,
                        action.cost_cents,
                    ),
                ),
            )

    async def expire_due(self) -> int:
        """Expire every pending approval whose window has passed."""
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            return await repository.expire_due(uow.session, now=now)


async def lapse_pending_approvals_for_threads(
    session: AsyncSession, *, thread_ids: Sequence[str]
) -> int:
    """Expire every pending approval on these threads in the caller's transaction.

    Revoking a friendship closes its threads and lapses an unanswered approval
    so its action never executes (FEAT-003; Flow 9 alternate path C). The caller
    supplies its own session so the friendship change, the thread close, and the
    approval lapse commit together; the Action row stays proposed.
    """
    return await repository.lapse_pending_for_threads(session, thread_ids=thread_ids)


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
        parameters: Mapping[str, object] | None = None,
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
                parameters=parameters,
            )
        )


def approval_requirement(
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


@dataclass(frozen=True)
class _PlanEdit:
    """The plan an approved decision would record, and whether it changed."""

    description: str
    parameters: dict[str, Any]
    cost_cents: int
    changed: bool


def _plan_parameters(proposal: ActionProposalInput) -> tuple[dict[str, Any], int]:
    """Validate a proposal's category payload and return it with its cost.

    A proposal that predates plan parameters carries none; it is stored as an
    empty payload so the conversation bridge keeps recording through the same
    port. Once a caller supplies parameters, the payload must match the
    category's Action.parameters shape. A purchase must target Stripe and its
    amount must equal the cost shown to the owner (C-001 revision 11, FEAT-006).
    """
    if proposal.parameters is None:
        return {}, proposal.cost_cents
    try:
        parameters = validate_parameters(proposal.category, proposal.parameters)
    except ValidationError as exc:
        raise ProblemException(status=422, detail=_INVALID_PLAN_DETAIL) from exc
    cost_cents = proposal.cost_cents
    if proposal.category is ActionClass.PURCHASE:
        if proposal.target_service is not TargetService.STRIPE:
            raise ProblemException(status=422, detail=_PURCHASE_TARGET_DETAIL)
        amount = parameters.get("amountCents")
        if not isinstance(amount, int):
            raise ProblemException(status=422, detail=_INVALID_PLAN_DETAIL)
        if amount != cost_cents:
            raise ProblemException(status=422, detail=_PURCHASE_AMOUNT_DETAIL)
    return parameters, cost_cents


def _edited_values(action: Action, payload: DecideApprovalRequest) -> _PlanEdit:
    """Merge an approved edit into the plan the approval was bound to.

    A field the category does not carry, a value outside the category's
    Action.parameters shape, or an edit that changes nothing is refused with 422
    and leaves the approval pending. The returned values are what policy is
    re-evaluated with; the action row changes only after that decision allows it
    (FEAT-007, C-001 revision 11).
    """
    edits = payload.edits
    if edits is None:
        return _PlanEdit(
            description=action.description,
            parameters=dict(action.parameters),
            cost_cents=action.cost_cents,
            changed=False,
        )
    description = action.description
    parameters = dict(action.parameters)
    if edits.description is not None:
        description = edits.description
    if edits.parameters is not None:
        supplied = edits.parameters.model_dump(mode="json", exclude_unset=True)
        unexpected = set(supplied) - category_parameter_fields(action.category)
        if unexpected:
            raise ProblemException(status=422, detail=_WRONG_CATEGORY_EDIT_DETAIL)
        try:
            parameters = validate_parameters(action.category, {**parameters, **supplied})
        except ValidationError as exc:
            raise ProblemException(status=422, detail=_INVALID_EDIT_DETAIL) from exc
    cost_cents = action.cost_cents
    if action.category is ActionClass.PURCHASE:
        amount = parameters.get("amountCents")
        if isinstance(amount, int):
            cost_cents = amount
    if (
        description == action.description
        and parameters == action.parameters
        and cost_cents == action.cost_cents
    ):
        raise ProblemException(status=422, detail=_UNCHANGED_EDITS_DETAIL)
    return _PlanEdit(
        description=description,
        parameters=parameters,
        cost_cents=cost_cents,
        changed=True,
    )


def _version_snapshot(
    *,
    version_number: int,
    source: str,
    description: str,
    parameters: dict[str, Any],
    cost_cents: int,
    created_at: datetime,
) -> dict[str, Any]:
    """Build one immutable Action version in the shape Action.versions carries."""
    return ActionVersionModel(
        versionNumber=version_number,
        source=source,  # type: ignore[arg-type]
        description=description,
        parameters=parameters,
        costCents=cost_cents,
        createdAt=as_utc(created_at),
    ).model_dump(mode="json")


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


def _edit_reason(
    previous_description: str,
    previous_cost_cents: int,
    approved_description: str,
    approved_cost_cents: int,
) -> str:
    """Describe the proposed and approved versions for the append-only audit."""
    reason = (
        "Plan edited before approval. "
        f"Proposed: {previous_description} at {previous_cost_cents} cents. "
        f"Approved: {approved_description} at {approved_cost_cents} cents."
    )
    if len(reason) <= _AUDIT_REASON_MAX_LENGTH:
        return reason
    return reason[: _AUDIT_REASON_MAX_LENGTH - 3] + "..."


def action_model(action: Action) -> ActionModel:
    return ActionModel(
        id=action.id,
        threadId=action.thread_id,
        actorShadowId=action.actor_shadow_id,
        ownerUserId=action.owner_user_id,
        category=action.category,
        targetService=action.target_service,
        description=action.description,
        parameters=action.parameters,
        riskLevel=action.risk_level,
        status=action.status,
        reversible=action.reversible,
        costCents=action.cost_cents,
        externalReference=action.external_reference,
        failureReason=action.failure_reason,
        versions=[ActionVersionModel.model_validate(version) for version in action.versions],
        createdAt=as_utc(action.created_at),
        executedAt=None if action.executed_at is None else as_utc(action.executed_at),
    )


def _approval_model(approval: Approval) -> ApprovalModel:
    return ApprovalModel(
        id=approval.id,
        actionId=approval.action_id,
        ownerUserId=approval.owner_user_id,
        status=approval.status,
        note=approval.note,
        createdAt=as_utc(approval.created_at),
        expiresAt=as_utc(approval.expires_at),
        decidedAt=(
            None if approval.decided_at is None else as_utc(approval.decided_at)
        ),
    )


def as_utc(value: datetime) -> datetime:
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
        return encode_cursor(as_utc(last.created_at), last.id)
    action = last
    assert isinstance(action, Action)
    return encode_cursor(as_utc(action.created_at), action.id)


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
    "lapse_pending_approvals_for_threads",
    "proposal_idempotency_key",
]
