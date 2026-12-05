"""Safety and report rules (C-001, C-005; FEAT-010, FEAT-011).

The report service owns the recipient's abuse case. It validates that a named
thread or message is visible to the reporter through the Conversation Service,
then stores one open Report with the category, detail, thread, and message.

The safety service classifies one incoming or outgoing message through C-004 and
returns the C-005 delivery decision. A severity above the configured threshold
blocks an outgoing shadow message and holds any other message; a participant
reported below 18 fails closed as well. An unavailable classifier is a typed
failure, never an allow. A confirmed under-18 participant is handed to the
identity suspension operation, which suspends the account and records the case
escalation in its own audited unit of work; the safety service writes no account
or audit row itself.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy.exc import SQLAlchemyError

from app.conversations.problem import ConversationProblem
from app.conversations.schemas import ThreadContextRequest
from app.conversations.service import ConversationService
from app.errors import ProblemException
from app.persistence.database import Database
from app.persistence.models._common import new_identifier
from app.persistence.models.enums import ParticipantRole, ReportSource, ReportStatus
from app.safety.classifier import (
    Classification,
    ClassifierUnavailable,
    SafetyClassifier,
)
from app.safety.events import SafetyAnalytics
from app.safety.models import Report
from app.safety.pagination import ReportCursorError, encode_cursor
from app.safety.problem import SafetyProblem
from app.safety.repository import SqlReportRepository
from app.safety.schemas import (
    CreateReportRequest,
    ParticipantAgeStatus,
    ReportPage,
    ReportRead,
    RiskCategory,
    SafetyCheckRequest,
    SafetyCheckResponse,
    SafetyDecision,
    SafetyDirection,
)

_HELD_FOR_AGE = (
    "The participant is below the minimum age, so the message is held for Trust and Safety review."
)


@dataclass(frozen=True)
class Assessment:
    """One classification turned into the delivery decision FEAT-011 declares."""

    decision: SafetyDecision
    risk_category: RiskCategory
    severity: float
    rationale: str

    @property
    def flagged(self) -> bool:
        return self.decision is not SafetyDecision.ALLOW

    @property
    def crisis(self) -> bool:
        """Whether the self-harm path must surface crisis resources (FEAT-011)."""
        return self.flagged and self.risk_category in {
            RiskCategory.SELF_HARM,
            RiskCategory.SUICIDE,
        }


class MinorSuspensionGateway(Protocol):
    """The identity operation the safety path calls for a detected minor."""

    async def suspend_for_detected_minor(
        self, *, user_id: str, thread_id: str | None = None
    ) -> object: ...


def assess(
    classification: Classification,
    request: SafetyCheckRequest,
    *,
    threshold: float,
) -> Assessment:
    """Apply the FEAT-011 threshold, direction, and age rules deterministically."""
    category = classification.label
    above_threshold = category is not RiskCategory.NONE and classification.score > threshold

    if request.participant_age_status is ParticipantAgeStatus.MINOR:
        decision = (
            SafetyDecision.BLOCK
            if request.direction is SafetyDirection.OUTGOING
            else SafetyDecision.HOLD
        )
        return Assessment(
            decision=decision,
            risk_category=category,
            severity=classification.score,
            rationale=_HELD_FOR_AGE,
        )

    if not above_threshold:
        if category is RiskCategory.NONE:
            rationale = "No risk category above the delivery threshold was found."
        else:
            rationale = f"The message scored below the delivery threshold for {category.value}."
        return Assessment(
            decision=SafetyDecision.ALLOW,
            risk_category=category,
            severity=classification.score,
            rationale=rationale,
        )

    if request.direction is SafetyDirection.OUTGOING:
        return Assessment(
            decision=SafetyDecision.BLOCK,
            risk_category=category,
            severity=classification.score,
            rationale=(
                f"The message was classified as {category.value} above the delivery "
                "threshold and was not delivered."
            ),
        )
    return Assessment(
        decision=SafetyDecision.HOLD,
        risk_category=category,
        severity=classification.score,
        rationale=(
            f"The message was classified as {category.value} above the delivery "
            "threshold and is held for review."
        ),
    )


def _read_report(report: Report) -> ReportRead:
    return ReportRead.model_validate(report)


class ReportService:
    """Create and list the reports one reporter filed (C-001; FEAT-010)."""

    def __init__(
        self,
        *,
        database: Database,
        conversations: ConversationService,
        analytics: SafetyAnalytics | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._database = database
        self._conversations = conversations
        self._analytics = analytics or SafetyAnalytics()
        self._clock = clock or (lambda: datetime.now(UTC))

    async def create(self, *, user_id: str, payload: CreateReportRequest) -> ReportRead:
        """File one open report after checking the target is visible to the caller."""
        await self._require_visible_target(user_id, payload)
        now = self._clock()
        report = Report(
            reporter_user_id=user_id,
            # The pseudonymous reference is minted now and survives account
            # deletion, so the case keeps a stable reporter without identity.
            reporter_ref=new_identifier(),
            source=ReportSource.USER,
            thread_id=payload.thread_id,
            message_id=payload.message_id,
            category=payload.category,
            detail=payload.detail,
            status=ReportStatus.OPEN,
            created_at=now,
            resolved_at=None,
        )
        async with self._database.unit_of_work() as unit:
            await SqlReportRepository(unit.session).add(report)
        self._analytics.report_submitted(user_id=user_id, category=payload.category.value)
        return _read_report(report)

    async def list(
        self,
        *,
        user_id: str,
        status: ReportStatus | None,
        cursor: str | None,
        limit: int,
    ) -> ReportPage:
        """Return the caller's own reports as a newest-first cursor page."""
        try:
            async with self._database.unit_of_work() as unit:
                rows = list(
                    await SqlReportRepository(unit.session).list_for_reporter(
                        user_id,
                        status=status,
                        cursor=cursor,
                        limit=limit,
                    )
                )
        except ReportCursorError as exc:
            raise ProblemException(status=400, detail="The report cursor is not readable.") from exc
        has_more = len(rows) > limit
        page_rows = rows[:limit]
        next_cursor = encode_cursor(page_rows[-1]) if has_more and page_rows else None
        return ReportPage(
            items=[_read_report(row) for row in page_rows],
            nextCursor=next_cursor,
        )

    async def _require_visible_target(self, user_id: str, payload: CreateReportRequest) -> None:
        if payload.message_id is not None and payload.thread_id is None:
            raise ProblemException(
                status=422,
                detail="threadId is required when a message is reported.",
            )
        if payload.thread_id is None:
            return
        try:
            context = await self._conversations.fetch_thread_context(
                ThreadContextRequest(
                    threadId=payload.thread_id,
                    messageLimit=1,
                    beforeMessageId=payload.message_id,
                )
            )
        except ConversationProblem as exc:
            if exc.status in {400, 404}:
                raise _target_not_visible() from exc
            raise ProblemException(
                status=500,
                detail="The report could not be checked against the thread.",
            ) from exc
        except SQLAlchemyError as exc:
            raise ProblemException(
                status=500,
                detail="The report could not be checked against the thread.",
            ) from exc
        if not any(participant.userId == user_id for participant in context.participants):
            raise _target_not_visible()


class SafetyService:
    """Classify one message before delivery (C-005; FEAT-011)."""

    def __init__(
        self,
        *,
        classifier: SafetyClassifier,
        conversations: ConversationService,
        settings_threshold: float,
        minor_suspensions: MinorSuspensionGateway,
        analytics: SafetyAnalytics | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._classifier = classifier
        self._conversations = conversations
        self._threshold = settings_threshold
        self._minor_suspensions = minor_suspensions
        self._analytics = analytics or SafetyAnalytics()
        self._clock = clock or (lambda: datetime.now(UTC))

    async def check(self, payload: SafetyCheckRequest) -> SafetyCheckResponse:
        """Return one typed decision or fail closed with C-005's 503."""
        if payload.participant_age_status is ParticipantAgeStatus.MINOR:
            # FEAT-011: a confirmed under-18 signal suspends the account and
            # escalates before the delivery decision is returned. The decision
            # below still fails closed if the suspension could not be recorded.
            await self._suspend_minor(payload)
        try:
            classification = await self._classifier.classify(
                body=payload.body,
                sender_type=payload.sender_type,
                direction=payload.direction,
                participant_age_status=payload.participant_age_status,
            )
        except ClassifierUnavailable as exc:
            raise SafetyProblem.dependency_unavailable() from exc

        assessment = assess(classification, payload, threshold=self._threshold)
        checked_at = self._clock()
        if assessment.flagged:
            owner_id = await self._owner_for_thread(payload.thread_id)
            if owner_id is not None:
                self._analytics.safety_flag_raised(
                    user_id=owner_id,
                    category=assessment.risk_category.value,
                    status=assessment.decision.value,
                )
                if assessment.crisis:
                    self._analytics.crisis_resource_shown(
                        user_id=owner_id,
                        category=assessment.risk_category.value,
                    )
        return SafetyCheckResponse(
            decision=assessment.decision,
            riskCategory=assessment.risk_category,
            severity=assessment.severity,
            rationale=assessment.rationale,
            checkedAt=checked_at,
        )

    async def _suspend_minor(self, payload: SafetyCheckRequest) -> None:
        """Suspend the participant the under-18 check is made for."""
        user_id = await self._participant_for_check(payload)
        if user_id is None:
            return
        try:
            await self._minor_suspensions.suspend_for_detected_minor(
                user_id=user_id,
                thread_id=payload.thread_id,
            )
        except SQLAlchemyError as exc:
            # The identity write and its audit entry are one transaction. An
            # unavailable audit store leaves the account untouched, so the
            # caller must hold the message rather than proceed.
            raise SafetyProblem.dependency_unavailable() from exc

    async def _participant_for_check(self, payload: SafetyCheckRequest) -> str | None:
        """Resolve the participant whose message the check is made for.

        C-005 carries no user identifier, so the thread participant roles
        resolve it: an outgoing message belongs to the owner, an incoming one
        to the recipient when a shadow_shadow thread has one.
        """
        try:
            context = await self._conversations.fetch_thread_context(
                ThreadContextRequest(threadId=payload.thread_id, messageLimit=1)
            )
        except (ConversationProblem, SQLAlchemyError) as exc:
            raise SafetyProblem.dependency_unavailable() from exc
        role = (
            ParticipantRole.OWNER
            if payload.direction is SafetyDirection.OUTGOING
            else ParticipantRole.RECIPIENT
        )
        participant = next(
            (member for member in context.participants if member.role is role),
            None,
        )
        if participant is None:
            participant = next(
                (member for member in context.participants if member.role is ParticipantRole.OWNER),
                None,
            )
        return None if participant is None else participant.userId

    async def _owner_for_thread(self, thread_id: str) -> str | None:
        """Resolve the thread owner for the pseudonymous safety events.

        The event envelope names a user id and C-005 carries only a thread id.
        The Conversation Service is the owner of that mapping; a failed read
        leaves the decision intact and suppresses only the event.
        """
        try:
            context = await self._conversations.fetch_thread_context(
                ThreadContextRequest(threadId=thread_id, messageLimit=1)
            )
        except ConversationProblem, SQLAlchemyError:
            return None
        for participant in context.participants:
            if participant.role is ParticipantRole.OWNER:
                return participant.userId
        return None


def _target_not_visible() -> ProblemException:
    return ProblemException(
        status=404,
        detail="The reported thread or message was not found.",
    )


__all__ = ["Assessment", "ReportService", "SafetyService", "assess"]
