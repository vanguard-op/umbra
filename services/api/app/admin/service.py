"""Case read, resolution, and safety hold clearance (C-002; FEAT-011, FEAT-014).

One case assembles the report, its thread transcript, participants, action
history, friendship, reporter, owner, and shadow for Screen 21. Resolution and
hold clearance are privileged: each writes its append-only audit entry through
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
    AdminReportResolutionRequest,
    AdminUserView,
)
from app.audit import service as audit_service
from app.audit.schemas import AuditEntry
from app.conversations.schemas import (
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
from app.persistence.models.conversations import Message, Thread, ThreadParticipant
from app.persistence.models.enums import (
    ActorRole,
    AuditTargetType,
    ParticipantRole,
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
_DECIDED = frozenset({ReportStatus.RESOLVED, ReportStatus.DISMISSED})
_AUDIT_UNAVAILABLE = (
    "The audit store is unavailable, so the privileged action was not recorded."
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


def _admin_user(row: User) -> AdminUserView:
    return AdminUserView(id=row.id, display_name=row.display_name, status=row.status)


class AdminCaseService:
    """Read one case and perform the two Phase 1 enforcement writes."""

    def __init__(
        self,
        *,
        database: Database,
        analytics: AdminAnalytics | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._database = database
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

    async def clear_hold(
        self,
        *,
        report_id: str,
        reason: str,
        actor: Principal,
    ) -> None:
        """Record a hold clearance; a report without a held message is a conflict."""
        async with self._database.unit_of_work() as unit:
            repository = AdminCaseRepository(unit.session)
            report = await repository.get_report(report_id)
            if report is None:
                raise _not_found()
            if report.message_id is None or report.status in _DECIDED:
                raise ProblemException(
                    status=409,
                    detail="The report has no message on hold.",
                )
            try:
                await audit_service.record_hold_clearance(
                    unit.session,
                    actor_id=actor.userId,
                    actor_role=ActorRole(actor.role.value),
                    target_id=report_id,
                    reason=reason,
                )
            except SQLAlchemyError as exc:
                raise _audit_unavailable() from exc

    async def _assemble(
        self, repository: AdminCaseRepository, report: Report
    ) -> AdminCaseDetail:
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

        reporter = await repository.get_user(report.reporter_user_id)
        if reporter is None:
            raise ProblemException(
                status=500,
                detail="The case could not be assembled.",
            )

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
            thread=None if thread is None else _thread_model(thread),
            participants=[_participant_model(row) for row in participants],
            messages=[_message_model(row) for row in messages],
            actions=[_action_model(row) for row in actions],
            friendship=friendship,
            reporter=_admin_user(reporter),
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


def _already_decided() -> ProblemException:
    return ProblemException(
        status=409,
        detail="This case is already decided. Reopen it to change the decision.",
    )


def _audit_unavailable() -> ProblemException:
    return ProblemException(status=503, detail=_AUDIT_UNAVAILABLE)


__all__ = ["AdminCaseService"]
