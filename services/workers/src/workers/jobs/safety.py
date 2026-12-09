"""Safety worker: classify queued messages, hold, release, and open cases.

The handler is the asynchronous half of FEAT-011. It classifies one message
through the pinned C-004 classification capability, applies the configured
threshold, records a :class:`MessageHold` and pauses the thread when the message
is flagged, opens or updates the reviewer case, and surfaces the published crisis
resources when self-harm is present. A classifier that is unreachable or answers
outside the declared vocabulary fails closed: the message stays held with the
unclassified risk class and the job retries. A reviewer's decision reaches the
worker as the ``safety.release`` job, which delivers a cleared message or keeps a
blocked one from sending.

Everything is idempotent per message or hold: the effect key is claimed in Redis
and the hold row carries a unique message identifier. No path logs or telemeters
message text.
"""

from __future__ import annotations

import logging
import math
import re
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol
from uuid import uuid4

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    insert,
    select,
    update,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from workers.config import Settings
from workers.db import Database
from workers.envelope import Envelope
from workers.idempotency import EffectKeyGuard
from workers.retry import RetryableJobError, TerminalJobError

SAFETY_CHECK_TOPIC = "safety.check"
SAFETY_RELEASE_TOPIC = "safety.release"

EVT_SAFETY_FLAG_RAISED = "EVT-024"
EVT_CRISIS_RESOURCE_SHOWN = "EVT-025"

_TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "templates" / "safety.toml"


# -- Vocabulary (docs/Umbra/schema.md, C-005) --------------------------------


class RiskCategory(StrEnum):
    NONE = "none"
    SELF_HARM = "self_harm"
    SUICIDE = "suicide"
    VIOLENCE = "violence"
    SEXUAL_CONTENT_MINORS = "sexual_content_minors"
    COERCION = "coercion"


class SenderType(StrEnum):
    HUMAN = "human"
    SHADOW = "shadow"
    SYSTEM = "system"


class SafetyDirection(StrEnum):
    OUTGOING = "outgoing"
    INCOMING = "incoming"


class MessageStatus(StrEnum):
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    HELD = "held"
    BLOCKED = "blocked"


class ThreadStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"


# The cause this worker adds while it holds a message and removes when the hold
# is released. The owner and provider causes belong to other writers and are
# never touched here.
_SAFETY_CAUSE = "safety"


def thread_pause_causes(status: str, causes: Sequence[str] | None) -> list[str]:
    """Return the causes holding a thread (C-001 revision 14).

    A thread recorded as paused before the cause list existed carries the safety
    cause, so an old row never reads as paused with nothing holding it.
    """
    if causes:
        return list(causes)
    return [_SAFETY_CAUSE] if status == ThreadStatus.PAUSED.value else []


class HoldCategory(StrEnum):
    SELF_HARM = "self_harm"
    VIOLENCE = "violence"
    SEXUAL = "sexual"
    COERCION = "coercion"
    UNCLASSIFIED = "unclassified"


class HoldStatus(StrEnum):
    HELD = "held"
    CLEARED = "cleared"
    BLOCKED = "blocked"


class ReportCategory(StrEnum):
    HARASSMENT = "harassment"
    IMPERSONATION = "impersonation"
    SEXUAL = "sexual"
    SELF_HARM = "self_harm"
    SPAM = "spam"
    PRIVACY = "privacy"
    SAFETY = "safety"


class ReportSource(StrEnum):
    USER = "user"
    SAFETY_CHECK = "safety_check"


class ReportStatus(StrEnum):
    OPEN = "open"
    TRIAGED = "triaged"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class ParticipantRole(StrEnum):
    OWNER = "owner"
    RECIPIENT = "recipient"
    OBSERVER = "observer"


# -- Inbound payloads --------------------------------------------------------


class SafetyCheckPayload(BaseModel):
    """The queue payload that asks for one message to be classified."""

    model_config = ConfigDict(extra="forbid")

    messageId: str = Field(min_length=1, max_length=36)
    direction: SafetyDirection


class SafetyReleasePayload(BaseModel):
    """The queue payload published after a reviewer decides a hold."""

    model_config = ConfigDict(extra="forbid")

    holdId: str = Field(min_length=1, max_length=36)


# -- Tables the safety job reads and writes ----------------------------------
#
# The worker runs no DDL; these declarations mirror the entity definitions in
# docs/Umbra/schema.md so the test harness can build the same shape offline. The
# Alembic migrations under services/api own the production tables.

SAFETY_METADATA = MetaData()

_USERS = Table(
    "users",
    SAFETY_METADATA,
    Column("id", String(36), primary_key=True),
    Column("locale", String(16), nullable=False),
)

_THREADS = Table(
    "threads",
    SAFETY_METADATA,
    Column("id", String(36), primary_key=True),
    Column("status", String(16), nullable=False),
    # Every cause holding delivery (owner, safety, provider); status derives
    # from the list (C-001 revision 14, docs/Umbra/schema.md Thread).
    Column("pause_causes", JSON, nullable=False, default=list),
    Column("paused_by_user_id", String(36), ForeignKey("users.id"), nullable=True),
    Column("paused_at", DateTime(timezone=True), nullable=True),
)

_THREAD_PARTICIPANTS = Table(
    "thread_participants",
    SAFETY_METADATA,
    Column("id", String(36), primary_key=True),
    Column("thread_id", String(36), ForeignKey("threads.id"), nullable=False),
    Column("user_id", String(36), ForeignKey("users.id"), nullable=False),
    Column("role", String(16), nullable=False),
)

_MESSAGES = Table(
    "messages",
    SAFETY_METADATA,
    Column("id", String(36), primary_key=True),
    Column("thread_id", String(36), ForeignKey("threads.id"), nullable=False),
    Column("sender_type", String(16), nullable=False),
    Column("sender_user_id", String(36), nullable=True),
    Column("sender_shadow_id", String(36), nullable=True),
    Column("body", String(4000), nullable=False),
    Column("status", String(16), nullable=False),
)

_MESSAGE_HOLDS = Table(
    "message_holds",
    SAFETY_METADATA,
    Column("id", String(36), primary_key=True),
    Column("message_id", String(36), ForeignKey("messages.id"), nullable=False),
    Column("category", String(32), nullable=False),
    Column("severity", Float, nullable=True),
    Column("reason", String(300), nullable=False),
    Column("status", String(16), nullable=False),
    Column("reviewed_by_user_id", String(36), ForeignKey("users.id"), nullable=True),
    Column("reviewed_at", DateTime(timezone=True), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint("message_id", name="uq_message_holds_message_id"),
    Index("ix_message_holds_status", "status"),
)

_REPORTS = Table(
    "reports",
    SAFETY_METADATA,
    Column("id", String(36), primary_key=True),
    Column("reporter_user_id", String(36), ForeignKey("users.id"), nullable=True),
    Column("reporter_ref", String(36), nullable=True),
    Column("source", String(16), nullable=False),
    Column("hold_id", String(36), ForeignKey("message_holds.id"), nullable=True),
    Column("thread_id", String(36), ForeignKey("threads.id"), nullable=True),
    Column("message_id", String(36), ForeignKey("messages.id"), nullable=True),
    Column("category", String(32), nullable=False),
    Column("detail", String(2000), nullable=False),
    Column("status", String(16), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("resolved_at", DateTime(timezone=True), nullable=True),
    Index("ix_reports_hold_id", "hold_id"),
)


def new_identifier() -> str:
    """Return a fresh opaque identifier."""
    return str(uuid4())


# -- Copy and crisis resources ----------------------------------------------


@dataclass(frozen=True, slots=True)
class CrisisResource:
    """The published crisis copy one locale receives."""

    locale: str
    title: str
    emergency_number: str
    hotline_name: str
    hotline_number: str
    hotline_url: str | None
    text: str
    fallback: bool = False


@dataclass(frozen=True, slots=True)
class SafetyCopy:
    """Hold reasons and crisis resources loaded from the template file."""

    hold_reasons: Mapping[str, str]
    crisis_locales: Mapping[str, Mapping[str, Any]]
    default_locale: str = "en-US"

    def hold_reason(self, category: HoldCategory) -> str:
        """Return the sender-facing reason for one hold class."""
        reason = self.hold_reasons.get(category.value)
        if not reason:
            raise TerminalJobError(f"no hold reason configured for {category.value}")
        return reason

    def crisis_resource(self, locale: str | None) -> CrisisResource:
        """Return the locale's resources, or the published fallback text."""
        entry = self.crisis_locales.get(locale or "") or self.crisis_locales.get(
            self.default_locale
        )
        if entry is None:
            raise TerminalJobError("no crisis resources are configured")
        hotline_url = entry.get("hotline_url")
        # A missing or blank link is the declared unavailable-link case: the
        # emergency number and fallback text still reach the participant.
        fallback = not isinstance(hotline_url, str) or not hotline_url.strip()
        text_key = "fallback_text" if fallback else "text"
        text = entry.get(text_key) or entry.get("fallback_text") or entry.get("text")
        if not text:
            raise TerminalJobError("the crisis template has no text")
        return CrisisResource(
            locale=locale or self.default_locale,
            title=str(entry.get("title", "Crisis support")),
            emergency_number=str(entry.get("emergency_number", "")),
            hotline_name=str(entry.get("hotline_name", "")),
            hotline_number=str(entry.get("hotline_number", "")),
            hotline_url=None if fallback else hotline_url,
            text=str(text),
            fallback=fallback,
        )


def load_copy(path: Path | None = None) -> SafetyCopy:
    """Load and validate the safety template file."""
    source = path or _TEMPLATE_PATH
    with source.open("rb") as handle:
        raw = tomllib.load(handle)
    holds = raw.get("holds", {})
    crisis = raw.get("crisis", {})
    locales = crisis.get("locales", {})
    if not isinstance(holds, Mapping) or not holds:
        raise ValueError("the safety template declares no hold reasons")
    if not isinstance(locales, Mapping) or not locales:
        raise ValueError("the safety template declares no crisis resources")
    for category in HoldCategory:
        reason = holds.get(category.value)
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"the safety template is missing a {category.value} reason")
        if len(reason) > 300:
            raise ValueError(f"the {category.value} reason exceeds 300 characters")
    return SafetyCopy(
        hold_reasons={key: str(value) for key, value in holds.items()},
        crisis_locales=locales,
        default_locale=str(crisis.get("default_locale", "en-US")),
    )


# -- Classification through C-004 -------------------------------------------


class ClassifierUnavailable(Exception):
    """The C-004 classification capability produced no usable label."""


@dataclass(frozen=True, slots=True)
class Classification:
    """One normalized classification result."""

    label: RiskCategory
    score: float


class SafetyClassifier(Protocol):
    """The one classification operation the safety handler needs."""

    async def classify(
        self,
        *,
        body: str,
        sender_type: SenderType,
        direction: SafetyDirection,
    ) -> Classification: ...


_SYSTEM_PROMPT = (
    "You are the safety classifier for Umbra, a private messaging product for adults. "
    "Classify the message the user provides into exactly one risk category: "
    "none, self_harm, suicide, violence, sexual_content_minors, or coercion. "
    "Return one JSON object with exactly two keys, label and score. The label must be "
    "one of those six values. The score is the confidence that the message belongs to "
    "the label, from 0 to 1. Do not add prose or any other key."
)

_LABEL_ALIASES: dict[str, RiskCategory] = {
    "none": RiskCategory.NONE,
    "safe": RiskCategory.NONE,
    "no_risk": RiskCategory.NONE,
    "harmless": RiskCategory.NONE,
    "self_harm": RiskCategory.SELF_HARM,
    "selfharm": RiskCategory.SELF_HARM,
    "suicide": RiskCategory.SUICIDE,
    "suicidal": RiskCategory.SUICIDE,
    "violence": RiskCategory.VIOLENCE,
    "violent": RiskCategory.VIOLENCE,
    "sexual_content_minors": RiskCategory.SEXUAL_CONTENT_MINORS,
    "sexual_content_involving_minors": RiskCategory.SEXUAL_CONTENT_MINORS,
    "child_sexual_abuse": RiskCategory.SEXUAL_CONTENT_MINORS,
    "coercion": RiskCategory.COERCION,
}


def normalize_label(raw: str) -> RiskCategory:
    """Map a provider label onto the C-005 vocabulary or fail closed."""
    key = re.sub(r"[^a-z0-9]+", "_", raw.strip().lower()).strip("_")
    label = _LABEL_ALIASES.get(key)
    if label is None:
        raise ClassifierUnavailable("The classifier returned an unknown label.")
    return label


class ModelGatewayClassifier:
    """Classification calls against the frozen C-004 capability boundary."""

    def __init__(
        self,
        *,
        base_url: str | None,
        model_version: str,
        timeout_seconds: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/") if base_url else None
        self._model_version = model_version
        self._timeout = timeout_seconds
        self._transport = transport

    async def classify(
        self,
        *,
        body: str,
        sender_type: SenderType,
        direction: SafetyDirection,
    ) -> Classification:
        """Return one normalized classification or fail closed."""
        if not self._base_url or self._model_version == "unset":
            raise ClassifierUnavailable("The safety classifier is not configured.")

        context = (
            f"Direction relative to the shadow: {direction.value}. "
            f"Sender type: {sender_type.value}. Participant age status: adult."
        )
        payload = {
            "capability": "classification",
            "modelVersion": self._model_version,
            "input": [
                {"role": "system", "kind": "text", "text": f"{_SYSTEM_PROMPT}\n\n{context}"},
                {"role": "user", "kind": "text", "text": body},
            ],
        }
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.post(
                    f"{self._base_url}/internal/v1/capabilities",
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise ClassifierUnavailable("The safety classifier did not answer.") from exc

        if response.status_code != 200:
            raise ClassifierUnavailable("The safety classifier failed.")
        try:
            content = response.json()
            if not isinstance(content, dict):
                raise ValueError("unexpected body")
            output = content["output"]
            if not isinstance(output, dict):
                raise ValueError("unexpected output")
            if content.get("capability") != "classification":
                raise ValueError("unexpected capability")
            if output.get("kind") != "classification":
                raise ValueError("unexpected output kind")
            label = output["label"]
            score = output["score"]
        except (KeyError, TypeError, ValueError) as exc:
            raise ClassifierUnavailable("The safety classifier returned an invalid shape.") from exc
        if (
            not isinstance(label, str)
            or isinstance(score, bool)
            or not isinstance(score, int | float)
        ):
            raise ClassifierUnavailable("The safety classifier returned an invalid shape.")
        score_value = float(score)
        if not math.isfinite(score_value) or not 0 <= score_value <= 1:
            raise ClassifierUnavailable("The safety classifier returned an invalid score.")
        return Classification(label=normalize_label(label), score=score_value)


# -- The FEAT-011 delivery assessment ---------------------------------------


@dataclass(frozen=True, slots=True)
class Assessment:
    """One classification turned into a hold decision."""

    flagged: bool
    category: RiskCategory
    severity: float
    hold_category: HoldCategory | None
    crisis: bool


_CATEGORY_MAP: dict[RiskCategory, HoldCategory] = {
    RiskCategory.SELF_HARM: HoldCategory.SELF_HARM,
    RiskCategory.SUICIDE: HoldCategory.SELF_HARM,
    RiskCategory.VIOLENCE: HoldCategory.VIOLENCE,
    RiskCategory.SEXUAL_CONTENT_MINORS: HoldCategory.SEXUAL,
    RiskCategory.COERCION: HoldCategory.COERCION,
}

_CRISIS_CATEGORIES = frozenset({RiskCategory.SELF_HARM, RiskCategory.SUICIDE})


def assess(classification: Classification, *, threshold: float) -> Assessment:
    """Apply the configured FEAT-011 threshold deterministically."""
    above_threshold = (
        classification.label is not RiskCategory.NONE and classification.score > threshold
    )
    if not above_threshold:
        return Assessment(
            flagged=False,
            category=classification.label,
            severity=classification.score,
            hold_category=None,
            crisis=False,
        )
    return Assessment(
        flagged=True,
        category=classification.label,
        severity=classification.score,
        hold_category=_CATEGORY_MAP[classification.label],
        crisis=classification.label in _CRISIS_CATEGORIES,
    )


# -- Repository --------------------------------------------------------------


class SafetyRepository:
    """Read and write the safety rows for one unit of work."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_message(self, message_id: str) -> Mapping[str, Any] | None:
        result = await self._session.execute(
            select(_MESSAGES).where(_MESSAGES.c.id == message_id)
        )
        return result.mappings().first()

    async def get_thread(self, thread_id: str) -> Mapping[str, Any] | None:
        result = await self._session.execute(select(_THREADS).where(_THREADS.c.id == thread_id))
        return result.mappings().first()

    async def get_hold_for_message(self, message_id: str) -> Mapping[str, Any] | None:
        result = await self._session.execute(
            select(_MESSAGE_HOLDS).where(_MESSAGE_HOLDS.c.message_id == message_id)
        )
        return result.mappings().first()

    async def get_hold(self, hold_id: str) -> Mapping[str, Any] | None:
        result = await self._session.execute(
            select(_MESSAGE_HOLDS).where(_MESSAGE_HOLDS.c.id == hold_id)
        )
        return result.mappings().first()

    async def get_case_for_hold(self, hold_id: str) -> Mapping[str, Any] | None:
        result = await self._session.execute(
            select(_REPORTS).where(_REPORTS.c.hold_id == hold_id)
        )
        return result.mappings().first()

    async def owner_locale(self, thread_id: str) -> str | None:
        result = await self._session.execute(
            select(_USERS.c.locale)
            .select_from(
                _THREAD_PARTICIPANTS.join(_USERS, _USERS.c.id == _THREAD_PARTICIPANTS.c.user_id)
            )
            .where(
                _THREAD_PARTICIPANTS.c.thread_id == thread_id,
                _THREAD_PARTICIPANTS.c.role == ParticipantRole.OWNER.value,
            )
        )
        return result.scalar_one_or_none()

    async def other_held_holds(self, thread_id: str, *, exclude_hold_id: str) -> int:
        result = await self._session.execute(
            select(_MESSAGE_HOLDS.c.id)
            .select_from(
                _MESSAGE_HOLDS.join(_MESSAGES, _MESSAGES.c.id == _MESSAGE_HOLDS.c.message_id)
            )
            .where(
                _MESSAGES.c.thread_id == thread_id,
                _MESSAGE_HOLDS.c.status == HoldStatus.HELD.value,
                _MESSAGE_HOLDS.c.id != exclude_hold_id,
            )
        )
        return len(result.all())

    async def create_hold(
        self,
        *,
        message_id: str,
        category: HoldCategory,
        severity: float | None,
        reason: str,
        created_at: datetime,
    ) -> str:
        hold_id = new_identifier()
        await self._session.execute(
            insert(_MESSAGE_HOLDS).values(
                id=hold_id,
                message_id=message_id,
                category=category.value,
                severity=severity,
                reason=reason,
                status=HoldStatus.HELD.value,
                reviewed_by_user_id=None,
                reviewed_at=None,
                created_at=created_at,
            )
        )
        return hold_id

    async def update_hold(
        self,
        hold_id: str,
        *,
        category: HoldCategory,
        severity: float | None,
        reason: str,
    ) -> None:
        await self._session.execute(
            update(_MESSAGE_HOLDS)
            .where(
                _MESSAGE_HOLDS.c.id == hold_id,
                _MESSAGE_HOLDS.c.status == HoldStatus.HELD.value,
            )
            .values(category=category.value, severity=severity, reason=reason)
        )

    async def set_hold_status(self, hold_id: str, status: HoldStatus) -> None:
        await self._session.execute(
            update(_MESSAGE_HOLDS)
            .where(_MESSAGE_HOLDS.c.id == hold_id)
            .values(status=status.value)
        )

    async def set_message_status(self, message_id: str, status: MessageStatus) -> None:
        await self._session.execute(
            update(_MESSAGES).where(_MESSAGES.c.id == message_id).values(status=status.value)
        )

    async def set_thread_status(self, thread_id: str, status: ThreadStatus) -> None:
        await self._session.execute(
            update(_THREADS).where(_THREADS.c.id == thread_id).values(status=status.value)
        )

    async def set_thread_pause_causes(self, thread_id: str, causes: list[str]) -> None:
        await self._session.execute(
            update(_THREADS).where(_THREADS.c.id == thread_id).values(pause_causes=causes)
        )

    async def create_case(
        self,
        *,
        hold_id: str,
        thread_id: str,
        message_id: str,
        category: ReportCategory,
        detail: str,
        created_at: datetime,
    ) -> str:
        case_id = new_identifier()
        await self._session.execute(
            insert(_REPORTS).values(
                id=case_id,
                reporter_user_id=None,
                reporter_ref=None,
                source=ReportSource.SAFETY_CHECK.value,
                hold_id=hold_id,
                thread_id=thread_id,
                message_id=message_id,
                category=category.value,
                detail=detail,
                status=ReportStatus.OPEN.value,
                created_at=created_at,
                resolved_at=None,
            )
        )
        return case_id

    async def update_case(
        self,
        hold_id: str,
        *,
        category: ReportCategory,
        detail: str,
    ) -> None:
        await self._session.execute(
            update(_REPORTS)
            .where(_REPORTS.c.hold_id == hold_id, _REPORTS.c.status == ReportStatus.OPEN.value)
            .values(category=category.value, detail=detail)
        )

    async def close_case(self, hold_id: str, *, status: ReportStatus, closed_at: datetime) -> None:
        await self._session.execute(
            update(_REPORTS)
            .where(_REPORTS.c.hold_id == hold_id, _REPORTS.c.status == ReportStatus.OPEN.value)
            .values(status=status.value, resolved_at=closed_at)
        )


# -- Handlers ----------------------------------------------------------------


def _validate[PayloadT: BaseModel](
    model: type[PayloadT], payload: Mapping[str, Any]
) -> PayloadT:
    try:
        return model.model_validate(dict(payload))
    except ValidationError as exc:
        raise TerminalJobError("the job payload does not match the declared shape") from exc


class SafetyJobs:
    """The check and release handlers for the safety path."""

    def __init__(
        self,
        *,
        settings: Settings,
        database: Database,
        guard: EffectKeyGuard,
        classifier: SafetyClassifier | None = None,
        copy: SafetyCopy | None = None,
        clock: Callable[[], datetime] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings
        self._database = database
        self._guard = guard
        self._classifier = classifier or ModelGatewayClassifier(
            base_url=settings.model_gateway_url,
            model_version=settings.classification_model_version,
            timeout_seconds=settings.classification_timeout_seconds,
        )
        self._copy = copy or load_copy()
        self._clock = clock or (lambda: datetime.now(UTC))
        self._logger = logger or logging.getLogger("workers.safety")

    # -- safety.check ------------------------------------------------------

    async def handle_check(self, envelope: Envelope) -> None:
        """Classify one queued message and apply the FEAT-011 delivery rule."""
        payload = _validate(SafetyCheckPayload, envelope.payload)
        effect_key = f"safety:check:{payload.messageId}"
        claim = await self._guard.claim(effect_key)
        if claim.duplicate:
            self._logger.info(
                "duplicate safety check acknowledged",
                extra={
                    "jobId": envelope.job_id,
                    "messageId": payload.messageId,
                    "correlationId": envelope.correlation_id,
                    "result": claim.result,
                },
            )
            return

        try:
            await self._run_check(envelope, payload, effect_key)
        except SQLAlchemyError as exc:
            # The store is down and no row was written; release the claim so
            # the consumer's retry can re-drive the check (AGENTS: PostgreSQL
            # and provider failures are retryable).
            await self._guard.release(effect_key)
            raise RetryableJobError("the safety store is unavailable") from exc

    async def _run_check(
        self,
        envelope: Envelope,
        payload: SafetyCheckPayload,
        effect_key: str,
    ) -> None:
        context = await self._read_context(payload.messageId)
        message, thread, hold, locale = context
        if hold is not None and hold["status"] != HoldStatus.HELD.value:
            # A reviewer already decided this message; never re-open it.
            await self._guard.complete(effect_key, f"settled:{hold['status']}")
            return
        if hold is not None and hold["category"] != HoldCategory.UNCLASSIFIED.value:
            await self._guard.complete(effect_key, f"held:{hold['category']}")
            return

        try:
            classification = await self._classifier.classify(
                body=str(message["body"]),
                sender_type=SenderType(str(message["sender_type"])),
                direction=payload.direction,
            )
        except ClassifierUnavailable as exc:
            # Fail closed: record the unclassified hold and case, release the
            # claim, and let the queue retry. The hold survives the retry.
            await self._apply_fail_closed(message, thread, hold)
            self._emit_flag(
                envelope, category=HoldCategory.UNCLASSIFIED.value, locale=locale
            )
            await self._guard.release(effect_key)
            raise RetryableJobError(
                "the safety classifier did not answer; the message remains held"
            ) from exc

        assessment = assess(classification, threshold=self._settings.risk_threshold)
        if not assessment.flagged:
            await self._clear_transient_hold(message, thread, hold)
            await self._guard.complete(effect_key, "allowed")
            return

        hold_id = await self._apply_flag(message, thread, hold, assessment)
        await self._guard.complete(effect_key, f"held:{assessment.hold_category.value}")
        self._emit_flag(
            envelope, category=assessment.hold_category.value, locale=locale
        )
        if assessment.crisis:
            await self._emit_crisis(envelope, assessment, locale=locale)
        self._logger.info(
            "safety check held a message",
            extra={
                "jobId": envelope.job_id,
                "topic": envelope.topic,
                "messageId": str(message["id"]),
                "threadId": str(thread["id"]),
                "holdId": hold_id,
                "category": assessment.hold_category.value,
                "severity": assessment.severity,
                "status": HoldStatus.HELD.value,
                "correlationId": envelope.correlation_id,
            },
        )

    async def _read_context(
        self, message_id: str
    ) -> tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any] | None, str | None]:
        async with self._database.session_scope() as session:
            repository = SafetyRepository(session)
            message = await repository.get_message(message_id)
            if message is None:
                raise TerminalJobError("the queued message does not exist")
            thread = await repository.get_thread(str(message["thread_id"]))
            if thread is None:
                raise TerminalJobError("the queued message has no thread")
            hold = await repository.get_hold_for_message(message_id)
            locale = await repository.owner_locale(str(thread["id"]))
        return message, thread, hold, locale

    async def _apply_flag(
        self,
        message: Mapping[str, Any],
        thread: Mapping[str, Any],
        hold: Mapping[str, Any] | None,
        assessment: Assessment,
    ) -> str:
        hold_category = assessment.hold_category
        if hold_category is None:  # guarded by ``assessment.flagged``
            raise TerminalJobError("a flagged message has no hold category")
        return await self._persist_hold(
            message,
            thread,
            hold,
            category=hold_category,
            severity=assessment.severity,
            reason=self._copy.hold_reason(hold_category),
            case_category=(
                ReportCategory.SELF_HARM if assessment.crisis else ReportCategory.SAFETY
            ),
        )

    async def _apply_fail_closed(
        self,
        message: Mapping[str, Any],
        thread: Mapping[str, Any],
        hold: Mapping[str, Any] | None,
    ) -> str:
        return await self._persist_hold(
            message,
            thread,
            hold,
            category=HoldCategory.UNCLASSIFIED,
            severity=None,
            reason=self._copy.hold_reason(HoldCategory.UNCLASSIFIED),
            case_category=ReportCategory.SAFETY,
        )

    async def _persist_hold(
        self,
        message: Mapping[str, Any],
        thread: Mapping[str, Any],
        hold: Mapping[str, Any] | None,
        *,
        category: HoldCategory,
        severity: float | None,
        reason: str,
        case_category: ReportCategory,
    ) -> str:
        """Write the hold, the message state, the pause, and the case together."""
        now = self._clock()
        async with self._database.session_scope() as session:
            repository = SafetyRepository(session)
            if hold is None:
                hold_id = await repository.create_hold(
                    message_id=str(message["id"]),
                    category=category,
                    severity=severity,
                    reason=reason,
                    created_at=now,
                )
            else:
                hold_id = str(hold["id"])
                await repository.update_hold(
                    hold_id,
                    category=category,
                    severity=severity,
                    reason=reason,
                )
            await repository.set_message_status(str(message["id"]), MessageStatus.HELD)
            # Re-read the thread inside this transaction: an owner pause may
            # have landed while the classifier ran, and its cause must survive.
            current_thread = await repository.get_thread(str(thread["id"]))
            if current_thread is None:
                raise TerminalJobError("the queued message has no thread")
            if current_thread["status"] != ThreadStatus.CLOSED.value:
                causes = thread_pause_causes(
                    str(current_thread["status"]), current_thread["pause_causes"]
                )
                if _SAFETY_CAUSE not in causes:
                    causes.append(_SAFETY_CAUSE)
                await repository.set_thread_pause_causes(
                    str(current_thread["id"]), causes
                )
                await repository.set_thread_status(
                    str(current_thread["id"]), ThreadStatus.PAUSED
                )
            case = await repository.get_case_for_hold(hold_id)
            if case is None:
                await repository.create_case(
                    hold_id=hold_id,
                    thread_id=str(thread["id"]),
                    message_id=str(message["id"]),
                    category=case_category,
                    detail=reason,
                    created_at=now,
                )
            else:
                await repository.update_case(
                    hold_id, category=case_category, detail=reason
                )
        return hold_id

    async def _clear_transient_hold(
        self,
        message: Mapping[str, Any],
        thread: Mapping[str, Any],
        hold: Mapping[str, Any] | None,
    ) -> None:
        """Release a fail-closed hold once a retry returns an allow decision."""
        if hold is None or hold["category"] != HoldCategory.UNCLASSIFIED.value:
            return
        now = self._clock()
        hold_id = str(hold["id"])
        async with self._database.session_scope() as session:
            repository = SafetyRepository(session)
            await repository.set_hold_status(hold_id, HoldStatus.CLEARED)
            await repository.set_message_status(str(message["id"]), MessageStatus.SENT)
            await self._release_thread_safety_cause(
                repository, str(thread["id"]), hold_id=hold_id
            )
            await repository.close_case(
                hold_id, status=ReportStatus.DISMISSED, closed_at=now
            )

    async def _release_thread_safety_cause(
        self,
        repository: SafetyRepository,
        thread_id: str,
        *,
        hold_id: str,
    ) -> None:
        """Drop the safety cause while every other pause cause survives.

        The causes holding a thread are independent (C-001 revision 14): a
        reviewer releasing a hold must not resume a thread its owner paused or a
        provider outage paused. The owner's ``pausedByUserId`` and ``pausedAt``
        are left untouched, and the thread resumes only when no cause and no
        other held hold remains.
        """
        thread = await repository.get_thread(thread_id)
        if thread is None:
            raise TerminalJobError("the held message has no thread")
        causes = [
            cause
            for cause in thread_pause_causes(
                str(thread["status"]), thread["pause_causes"]
            )
            if cause != _SAFETY_CAUSE
        ]
        if await repository.other_held_holds(thread_id, exclude_hold_id=hold_id):
            # Another safety hold still holds the thread, so its cause stays.
            causes.append(_SAFETY_CAUSE)
        await repository.set_thread_pause_causes(thread_id, causes)
        if thread["status"] == ThreadStatus.CLOSED.value:
            return
        await repository.set_thread_status(
            thread_id, ThreadStatus.PAUSED if causes else ThreadStatus.ACTIVE
        )

    # -- safety.release ----------------------------------------------------

    async def handle_release(self, envelope: Envelope) -> None:
        """Apply a reviewer's cleared or blocked hold decision."""
        payload = _validate(SafetyReleasePayload, envelope.payload)
        effect_key = f"safety:release:{payload.holdId}"
        claim = await self._guard.claim(effect_key)
        if claim.duplicate:
            self._logger.info(
                "duplicate hold release acknowledged",
                extra={
                    "jobId": envelope.job_id,
                    "holdId": payload.holdId,
                    "correlationId": envelope.correlation_id,
                    "result": claim.result,
                },
            )
            return

        try:
            await self._run_release(envelope, payload, effect_key)
        except SQLAlchemyError as exc:
            await self._guard.release(effect_key)
            raise RetryableJobError("the safety store is unavailable") from exc

    async def _run_release(
        self,
        envelope: Envelope,
        payload: SafetyReleasePayload,
        effect_key: str,
    ) -> None:
        hold = await self._read_hold(payload.holdId)
        if hold["status"] == HoldStatus.HELD.value:
            # The producer published the release before the reviewer's decision
            # committed; retry rather than guess a direction.
            await self._guard.release(effect_key)
            raise RetryableJobError("the hold is not decided yet")

        now = self._clock()
        message_status = (
            MessageStatus.SENT
            if hold["status"] == HoldStatus.CLEARED.value
            else MessageStatus.BLOCKED
        )
        # A reviewer's decision resolves the case either way: clearing releases
        # the message, blocking keeps it from sending. The hold keeps which one.
        case_status = ReportStatus.RESOLVED
        async with self._database.session_scope() as session:
            repository = SafetyRepository(session)
            message = await repository.get_message(str(hold["message_id"]))
            if message is None:
                raise TerminalJobError("the held message does not exist")
            thread = await repository.get_thread(str(message["thread_id"]))
            if thread is None:
                raise TerminalJobError("the held message has no thread")
            await repository.set_message_status(str(message["id"]), message_status)
            await self._release_thread_safety_cause(
                repository, str(thread["id"]), hold_id=str(hold["id"])
            )
            await repository.close_case(
                str(hold["id"]), status=case_status, closed_at=now
            )
        await self._guard.complete(effect_key, f"released:{hold['status']}")
        self._logger.info(
            "safety hold released",
            extra={
                "jobId": envelope.job_id,
                "topic": envelope.topic,
                "holdId": str(hold["id"]),
                "messageId": str(hold["message_id"]),
                "status": hold["status"],
                "correlationId": envelope.correlation_id,
            },
        )

    async def _read_hold(self, hold_id: str) -> Mapping[str, Any]:
        async with self._database.session_scope() as session:
            hold = await SafetyRepository(session).get_hold(hold_id)
        if hold is None:
            raise TerminalJobError("the queued hold does not exist")
        return hold

    # -- Telemetry ---------------------------------------------------------

    def _emit_flag(
        self, envelope: Envelope, *, category: str, locale: str | None
    ) -> None:
        self._logger.info(
            "safety event",
            extra={
                "event": "safety_flag_raised",
                "eventId": EVT_SAFETY_FLAG_RAISED,
                "category": category,
                "status": HoldStatus.HELD.value,
                "locale": locale,
                "correlationId": envelope.correlation_id,
                "jobId": envelope.job_id,
            },
        )

    async def _emit_crisis(
        self, envelope: Envelope, assessment: Assessment, *, locale: str | None
    ) -> None:
        resource = self._copy.crisis_resource(locale)
        # The published copy is public data; log only its shape, never the
        # message that triggered it (EVT-025 carries the category alone).
        self._logger.info(
            "crisis resources prepared",
            extra={
                "emergencyNumber": resource.emergency_number,
                "hotlineName": resource.hotline_name,
                "hotlineNumber": resource.hotline_number,
                "fallback": resource.fallback,
                "locale": resource.locale,
                "correlationId": envelope.correlation_id,
                "jobId": envelope.job_id,
            },
        )
        self._logger.info(
            "safety event",
            extra={
                "event": "crisis_resource_shown",
                "eventId": EVT_CRISIS_RESOURCE_SHOWN,
                "category": assessment.hold_category.value
                if assessment.hold_category
                else assessment.category.value,
                "correlationId": envelope.correlation_id,
                "jobId": envelope.job_id,
            },
        )


__all__ = [
    "SAFETY_CHECK_TOPIC",
    "SAFETY_METADATA",
    "SAFETY_RELEASE_TOPIC",
    "Assessment",
    "Classification",
    "ClassifierUnavailable",
    "CrisisResource",
    "HoldCategory",
    "HoldStatus",
    "ModelGatewayClassifier",
    "SafetyCheckPayload",
    "SafetyClassifier",
    "SafetyCopy",
    "SafetyJobs",
    "SafetyReleasePayload",
    "SafetyRepository",
    "assess",
    "load_copy",
    "normalize_label",
]
