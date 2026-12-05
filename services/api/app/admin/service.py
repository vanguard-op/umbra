"""Case read, resolution, and safety hold decisions (C-002; FEAT-011, FEAT-014).

One case assembles the report, its hold, thread transcript, participants, action
history, friendship, reporter, owner, and shadow for Screen 21. Resolution and a
hold decision are privileged: each writes its append-only audit entry through
``app.audit.service`` inside the same unit of work, so an unavailable audit store
rolls the decision back instead of leaving an unaudited action behind.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from sqlalchemy.exc import SQLAlchemyError

from app.actions.schemas import ActionModel
from app.admin.events import AdminAnalytics
from app.admin.repository import AdminCaseRepository
from app.admin.schemas import (
    AdminCaseDetail,
    AdminHoldDecisionRequest,
    AdminReportResolutionRequest,
    AdminUserView,
)
from app.audit import service as audit_service
from app.audit.schemas import AuditEntry
from app.conversations.safety_jobs import SafetyJobQueue, SafetyJobsUnavailable
from app.conversations.schemas import (
    MessageHoldModel,
    MessageModel,
    ShadowModel,
    ThreadModel,
    ThreadParticipantModel,
)
from app.errors import ProblemException
from app.friends.schemas import FriendshipModel
from app.gateway.principal import Principal
from app.persistence.database import Database
from app.persistence.models.actions import Action
from app.persistence.models.conversations import (
    Message,
    MessageHold,
    Thread,
    ThreadParticipant,
)
from app.persistence.models.enums import (
    ActorRole,
    AuditTargetType,
    MessageHoldStatus,
    ParticipantRole,
    ReportSource,
    ReportStatus,
    ThreadKind,
)
from app.persistence.models.identity import Shadow, User
from app.persistence.models.safety import Report
from app.persistence.models.social import Friendship
from app.safety.schemas import ReportRead

_RESOLUTION_ACTION = {
    "resolved": "resolve_report",
    "dismissed": "dismiss_report",
}
_HOLD_DECISION_ACTION = {
    "cleared": "clear_message_hold",
    "blocked": "block_message_hold",
}
_DECIDED = frozenset({ReportStatus.RESOLVED, ReportStatus.DISMISSED})
_AUDIT_UNAVAILABLE = (
    "The audit store is unavailable, so the privileged action was not recorded."
)
_SAFETY_RELEASE_UNAVAILABLE = (
    "The safety release could not be queued, so the decision was not recorded."
)


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _report_model(row: Report) -> ReportRead:
    return ReportRead.model_validate(row)


def _thread_model(row: Thread) -> ThreadModel:
    return ThreadModel(
        id=row.id,
        kind=row.kind,
        status=row.status,
        disclosureState=row.disclosure_state,
        createdAt=_as_utc(row.created_at),
        lastMessageAt=_as_utc(row.last_message_at),
    )


def _participant_model(row: ThreadParticipant) -> ThreadParticipantModel:
    return ThreadParticipantModel(
        id=row.id,
        threadId=row.thread_id,
        userId=row.user_id,
        role=row.role,
        joinedAt=_as_utc(row.joined_at),
    )


def _message_model(row: Message) -> MessageModel:
    return MessageModel(
        id=row.id,
        threadId=row.thread_id,
        senderType=row.sender_type,
        senderUserId=row.sender_user_id,
        senderShadowId=row.sender_shadow_id,
        body=row.body,
        disclosureLabel=row.disclosure_label,
        status=row.status,
        createdAt=_as_utc(row.created_at),
    )


def _action_model(row: Action) -> ActionModel:
    return ActionModel(
        id=row.id,
        threadId=row.thread_id,
        actorShadowId=row.actor_shadow_id,
        ownerUserId=row.owner_user_id,
        category=row.category,
        targetService=row.target_service,
        description=row.description,
        riskLevel=row.risk_level,
        status=row.status,
        reversible=row.reversible,
        costCents=row.cost_cents,
        externalReference=row.external_reference,
        createdAt=_as_utc(row.created_at),
        executedAt=None if row.executed_at is None else _as_utc(row.executed_at),
    )


def _friendship_model(row: Friendship) -> FriendshipModel:
    return FriendshipModel(
        id=row.id,
        requesterId=row.requester_id,
        addresseeId=row.addressee_id,
        status=row.status,
        shadowConsent=row.shadow_consent,
        createdAt=_as_utc(row.created_at),
        respondedAt=None if row.responded_at is None else _as_utc(row.responded_at),
    )


def _shadow_model(row: Shadow) -> ShadowModel:
    return ShadowModel(
        id=row.id,
        userId=row.user_id,
        name=row.name,
        tone=row.tone,
        status=row.status,
        modelVersion=row.model_version,
        createdAt=_as_utc(row.created_at),
    )


def _hold_model(row: MessageHold) -> MessageHoldModel:
    return MessageHoldModel(
        id=row.id,
        messageId=row.message_id,
        category=row.category,
        severity=row.severity,
        reason=row.reason,
        status=row.status,
        reviewedByUserId=row.reviewed_by_user_id,
        reviewedAt=None if row.reviewed_at is None else _as_utc(row.reviewed_at),
        createdAt=_as_utc(row.created_at),
    )


def _admin_user(row: User) -> AdminUserView:
    return AdminUserView(id=row.id, display_name=row.display_name, status=row.status)


class AdminCaseService:
    """Read one case and perform the two Phase 1 enforcement writes."""

    def __init__(
        self,
        *,
        database: Database,
        safety: SafetyJobQueue,
        analytics: AdminAnalytics | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._database = database
        self._safety = safety
        self._analytics = analytics or AdminAnalytics()
        self._clock = clock or (lambda: datetime.now(UTC))

    async def get_case(self, *, report_id: str, actor: Principal) -> AdminCaseDetail:
        """Assemble one case, or answer 404 when it is not visible."""
        async with self._database.session() as session:
            repository = AdminCaseRepository(session)
            report = await repository.get_report(report_id)
            if report is None:
                raise _not_found()
            detail = await self._assemble(repository, report)
        self._analytics.case_opened(
            actor_id=actor.userId,
            status=report.status.value,
            category=report.category.value,
        )
        return detail

    async def resolve(
        self,
        *,
        report_id: str,
        payload: AdminReportResolutionRequest,
        actor: Principal,
    ) -> ReportRead:
        """Record a resolution and its audit entry in one unit of work."""
        now = self._clock()
        status = ReportStatus(payload.status)
        async with self._database.unit_of_work() as unit:
            repository = AdminCaseRepository(unit.session)
            report = await repository.get_report(report_id)
            if report is None:
                raise _not_found()
            if report.status in _DECIDED:
                raise _already_decided()
            changed = await repository.mark_resolved(
                report_id, status=status, resolved_at=now
            )
            if not changed:
                raise _already_decided()
            try:
                await audit_service.record(
                    unit.session,
                    AuditEntry(
                        actor_id=actor.userId,
                        actor_role=ActorRole(actor.role.value),
                        action=_RESOLUTION_ACTION[payload.status],
                        target_type=AuditTargetType.REPORT,
                        target_id=report_id,
                        reason=payload.reason,
                    ),
                )
            except SQLAlchemyError as exc:
                raise _audit_unavailable() from exc
            report.status = status
            report.resolved_at = now
        self._analytics.report_resolved(actor_id=actor.userId, status=status.value)
        return _report_model(report)

    async def decide_hold(
        self,
        *,
        hold_id: str,
        payload: AdminHoldDecisionRequest,
        actor: Principal,
    ) -> MessageHoldModel:
        """Clear or block a held message with one audited decision.

        The hold is updated conditionally so a second analyst cannot overwrite
        the first decision, and the audit entry commits with it (FEAT-011,
        FEAT-014, NFR-021).
        """
        now = self._clock()
        status = MessageHoldStatus(payload.status)
        async with self._database.unit_of_work() as unit:
            repository = AdminCaseRepository(unit.session)
            hold = await repository.get_hold(hold_id)
            if hold is None:
                raise _hold_not_found()
            if hold.status is not MessageHoldStatus.HELD:
                raise _hold_already_decided()
            changed = await repository.decide_hold(
                hold_id,
                status=status,
                reviewed_by_user_id=actor.userId,
                reviewed_at=now,
            )
            if not changed:
                raise _hold_already_decided()
            try:
                await audit_service.record(
                    unit.session,
                    AuditEntry(
                        actor_id=actor.userId,
                        actor_role=ActorRole(actor.role.value),
                        action=_HOLD_DECISION_ACTION[payload.status],
                        target_type=AuditTargetType.MESSAGE,
                        target_id=hold.message_id,
                        reason=payload.reason,
                    ),
                )
            except SQLAlchemyError as exc:
                raise _audit_unavailable() from exc
            # Publish the release before the decision commits: the worker retries
            # a hold that is still held, and a queue outage rolls the decision
            # back instead of leaving a decided hold the worker never sees.
            try:
                await self._safety.enqueue_release(hold_id=hold.id, occurred_at=now)
            except SafetyJobsUnavailable as exc:
                raise ProblemException(
                    status=503, detail=_SAFETY_RELEASE_UNAVAILABLE
                ) from exc
            hold.status = status
            hold.reviewed_by_user_id = actor.userId
            hold.reviewed_at = now
        return _hold_model(hold)

    async def _assemble(
        self, repository: AdminCaseRepository, report: Report
    ) -> AdminCaseDetail:
        hold: MessageHold | None = None
        if report.hold_id is not None:
            hold = await repository.get_hold(report.hold_id)

        thread: Thread | None = None
        participants: Sequence[ThreadParticipant] = ()
        messages: Sequence[Message] = ()
        actions: Sequence[Action] = ()
        if report.thread_id is not None:
            thread = await repository.get_thread(report.thread_id)
        if thread is not None:
            participants = await repository.list_participants(thread.id)
            messages = await repository.list_messages(thread.id)
            actions = await repository.list_actions(thread.id)

        reporter_row: User | None = None
        if report.reporter_user_id is not None:
            reporter_row = await repository.get_user(report.reporter_user_id)
        # A person-filed case keeps its pseudonymous reporterRef after the
        # account is deleted; a safety-check case never had a reporter. Neither
        # exposes a deleted identity, and the flag tells the console which one
        # it is showing (C-002, NFR-036).
        reporter_account_deleted = (
            reporter_row is None and report.source is ReportSource.USER
        )
        reporter = None if reporter_row is None else _admin_user(reporter_row)

        owner_participant = _participant_with_role(participants, ParticipantRole.OWNER)
        recipient_participant = _participant_with_role(
            participants, ParticipantRole.RECIPIENT
        )
        owner: AdminUserView | None = None
        shadow: ShadowModel | None = None
        if owner_participant is not None:
            owner_row = await repository.get_user(owner_participant.user_id)
            if owner_row is not None:
                owner = _admin_user(owner_row)
            shadow_row = await repository.get_shadow(owner_participant.user_id)
            if shadow_row is not None:
                shadow = _shadow_model(shadow_row)

        friendship: FriendshipModel | None = None
        if (
            thread is not None
            and thread.kind is ThreadKind.SHADOW_SHADOW
            and owner_participant is not None
            and recipient_participant is not None
        ):
            friendship_row = await repository.find_friendship(
                owner_participant.user_id, recipient_participant.user_id
            )
            if friendship_row is not None:
                friendship = _friendship_model(friendship_row)

        return AdminCaseDetail(
            report=_report_model(report),
            hold=None if hold is None else _hold_model(hold),
            thread=None if thread is None else _thread_model(thread),
            participants=[_participant_model(row) for row in participants],
            messages=[_message_model(row) for row in messages],
            actions=[_action_model(row) for row in actions],
            friendship=friendship,
            reporter=reporter,
            reporter_account_deleted=reporter_account_deleted,
            owner=owner,
            shadow=shadow,
        )


def _participant_with_role(
    participants: Sequence[ThreadParticipant], role: ParticipantRole
) -> ThreadParticipant | None:
    for participant in participants:
        if participant.role is role:
            return participant
    return None


def _not_found() -> ProblemException:
    return ProblemException(status=404, detail="The case was not found.")


def _hold_not_found() -> ProblemException:
    return ProblemException(status=404, detail="The safety hold was not found.")


def _hold_already_decided() -> ProblemException:
    return ProblemException(
        status=409,
        detail="This safety hold is already decided.",
    )


def _already_decided() -> ProblemException:
    return ProblemException(
        status=409,
        detail="This case is already decided. Reopen it to change the decision.",
    )


def _audit_unavailable() -> ProblemException:
    return ProblemException(status=503, detail=_AUDIT_UNAVAILABLE)


__all__ = ["AdminCaseService"]
