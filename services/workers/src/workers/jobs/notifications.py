"""Notification worker: preference-aware push and email delivery (FEAT-003).

The handler is the asynchronous half of the Notification Service
(``docs/Umbra/architecture.md``). It reads the owner's stored
:class:`NotificationPreference` and ``User.timeZone``, resolves the copy from
``templates/notifications.toml``, and delivers over the configured push or email
boundary. A non-urgent notice inside the owner's quiet window is not dropped: the
handler re-queues the same envelope for the instant the window ends, so the
notice arrives when the owner is available. Approval prompts, account-security
notices, and a Stripe authentication prompt bypass quiet hours: NFR-004 fixes
the prompt's visibility budget and the challenge expires.

An invite is the one notice addressed to a person who is not an owner: it carries
the single-use link and goes by email immediately, whatever the inviter's own
channels or quiet window say (FEAT-003, Flow 2).

Every job claims one effect key before delivery, so a redelivery produces no
second push or email. A provider timeout, rate limit, or 5xx raises
:class:`RetryableJobError`; a provider rejection or a payload that cannot be
rendered raises :class:`TerminalJobError`. Each attempt records a delivery
receipt carrying only pseudonymous identifiers, the channel, the status, and a
fixed reason code.

A digest notification is delivered here too: the builder persists the digest and
publishes one job, and this handler applies the owner's channels and quiet hours
and sends the /digest link. No digest is built here (FEAT-012, Screen 27).
"""

from __future__ import annotations

import asyncio
import logging
import re
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from pathlib import Path
from string import Template
from typing import Any, Protocol
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator
from pydantic.alias_generators import to_camel
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    func,
    select,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession

from workers.db import Database
from workers.envelope import Envelope
from workers.idempotency import EffectKeyGuard
from workers.retry import RetryableJobError, TerminalJobError

NOTIFICATION_DELIVERY_TOPIC = "notifications.deliver"

_TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "templates" / "notifications.toml"

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_CLOCK_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$")
_MAX_SKIP = timedelta(days=2)


# -- Vocabulary ---------------------------------------------------------------


class NotificationKind(StrEnum):
    """Why a notification is sent; the kind selects copy and quiet-hours policy."""

    INVITE = "invite"
    FRIEND_REQUEST = "friend_request"
    APPROVAL_PROMPT = "approval_prompt"
    SECURITY_NOTICE = "security_notice"
    ACTION_FAILED = "action_failed"
    ACTION_AUTHENTICATION = "action_authentication"
    DIGEST = "digest"


class NotificationChannel(StrEnum):
    """The owner's stored channel preference. ``both`` is not a transport."""

    PUSH = "push"
    EMAIL = "email"
    BOTH = "both"
    NONE = "none"


class DeliveryChannel(StrEnum):
    """One transport that can carry a notification."""

    PUSH = "push"
    EMAIL = "email"


class DeliveryStatus(StrEnum):
    """The outcome of one delivery attempt or the reason none was attempted."""

    SENT = "sent"
    FAILED = "failed"
    HELD = "held"
    SUPPRESSED = "suppressed"


class DeliveryReason(StrEnum):
    """Fixed reason codes; a provider message never reaches a receipt."""

    QUIET_HOURS = "quiet_hours"
    CHANNELS_OFF = "channels_off"
    CLIENT_UNAVAILABLE = "client_unavailable"
    NO_DESTINATION = "no_destination"
    DELIVERY_REJECTED = "delivery_rejected"
    DELIVERY_FAILED = "delivery_failed"
    TIMEOUT = "timeout"
    DIGEST_EMPTY = "digest_empty"
    DIGEST_FAILED = "digest_failed"


# NFR-004 and architecture.md: an approval prompt, an account-security notice,
# and a payment-authentication prompt arrive immediately, whatever the owner's
# quiet window says.
_QUIET_HOURS_BYPASS = frozenset(
    {
        NotificationKind.APPROVAL_PROMPT,
        NotificationKind.SECURITY_NOTICE,
        NotificationKind.ACTION_AUTHENTICATION,
    }
)


# -- Inbound payload ----------------------------------------------------------


class NotificationDeliveryPayload(BaseModel):
    """The queue payload that asks for one notification to be delivered.

    ``notificationId`` is the producer's stable identifier and the effect key:
    re-queuing the same notification never sends it twice. ``variables`` fills
    the template copy; ``data`` is the push deep-link payload. Neither is ever
    written to a log line or receipt.
    """

    model_config = ConfigDict(extra="forbid", alias_generator=to_camel, populate_by_name=True)

    notification_id: str = Field(min_length=1, max_length=128)
    kind: NotificationKind
    user_id: str = Field(min_length=1, max_length=36)
    digest_id: str | None = Field(default=None, max_length=36)
    email_to: str | None = Field(default=None, max_length=320)
    variables: dict[str, str] = Field(default_factory=dict)
    data: dict[str, str] = Field(default_factory=dict)
    urgent: bool = False

    @model_validator(mode="after")
    def _digest_needs_an_identifier(self) -> NotificationDeliveryPayload:
        if self.kind is NotificationKind.DIGEST and not self.digest_id:
            raise ValueError("a digest notification needs its digestId")
        return self

    @field_validator("email_to")
    @classmethod
    def _check_email(cls, value: str | None) -> str | None:
        if value is not None and not _EMAIL_PATTERN.match(value):
            raise ValueError("emailTo must be a plain email address")
        return value


# -- Provider boundaries ------------------------------------------------------
#
# The worker owns the APNs/FCM client and the transactional email adapter; a
# provider is injected so tests never open a socket. ``DeliveryUnavailable``
# marks a transient provider failure (timeout, rate limit, 5xx) and
# ``DeliveryRejected`` a failure no retry can fix (4xx, revoked destination).


@dataclass(frozen=True, slots=True)
class PushMessage:
    """One push prompt for an owner's registered devices."""

    user_id: str
    title: str
    body: str
    data: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class EmailMessage:
    """One transactional email; the body is plain text."""

    to: str
    subject: str
    text: str


class DeliveryUnavailable(Exception):
    """A transient provider failure worth another attempt."""


class DeliveryRejected(Exception):
    """A permanent provider rejection that no retry can fix."""


class PushClient(Protocol):
    """The push boundary; a provider message id is returned when one exists."""

    async def send(self, message: PushMessage) -> str | None: ...


class EmailClient(Protocol):
    """The email boundary; a provider message id is returned when one exists."""

    async def send(self, message: EmailMessage) -> str | None: ...


class JobScheduler(Protocol):
    """The queue operation a quiet-hours deferral needs.

    :class:`workers.consumer.RedisQueue` satisfies this protocol; the handler
    depends on the operation rather than the concrete queue.
    """

    async def enqueue(
        self, topic: str, envelope: Envelope, *, delay_seconds: float = 0.0
    ) -> None: ...


# -- Typed job settings -------------------------------------------------------


@dataclass(frozen=True, slots=True)
class NotificationJobSettings:
    """Delivery budgets and the conservative default for a missing preference.

    NFR-004 allows one second for a push prompt; email may take longer because it
    is the fallback channel. An owner with no saved ``NotificationPreference``
    gets push only: the in-app notice is always available, and the product never
    silently opts an owner into email.
    """

    push_timeout_seconds: float = 1.0
    email_timeout_seconds: float = 5.0
    default_channels: NotificationChannel = NotificationChannel.PUSH
    # Screen 27 opens at /digest; the email carries the same origin-qualified
    # link and the push data carries the route. A deployment overrides the origin
    # without changing the route the digest always uses.
    digest_link: str = "https://app.umbra.app/digest"


# -- Copy ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class NotificationCopy:
    """One rendered push or email body."""

    title: str
    body: str


@dataclass(frozen=True, slots=True)
class NotificationTemplates:
    """Channel copy loaded from ``templates/notifications.toml``."""

    entries: Mapping[str, Mapping[str, Mapping[str, str]]]

    def render(
        self,
        kind: NotificationKind,
        channel: DeliveryChannel,
        variables: Mapping[str, str],
    ) -> NotificationCopy:
        """Resolve the channel's copy and fill its declared placeholders."""
        entry = self.entries.get(kind.value, {}).get(channel.value)
        if entry is None:
            raise TerminalJobError(
                f"no {channel.value} copy is configured for {kind.value}"
            )
        key = "subject" if channel is DeliveryChannel.EMAIL else "title"
        heading = entry.get(key)
        body = entry.get("body")
        if not heading or not body:
            raise TerminalJobError(
                f"the {kind.value} {channel.value} copy is incomplete"
            )
        try:
            return NotificationCopy(
                title=Template(heading).substitute(variables),
                body=Template(body).substitute(variables),
            )
        except KeyError as exc:
            # The missing key names a template placeholder, never a value.
            raise TerminalJobError(
                f"the {kind.value} {channel.value} copy is missing {exc.args[0]}"
            ) from exc


def load_templates(path: Path | None = None) -> NotificationTemplates:
    """Load and validate the notification copy file."""
    source = path or _TEMPLATE_PATH
    with source.open("rb") as handle:
        raw = tomllib.load(handle)
    kinds = raw.get("kinds")
    if not isinstance(kinds, Mapping) or not kinds:
        raise ValueError("the notification template declares no copy")
    for kind in NotificationKind:
        channels = kinds.get(kind.value)
        if not isinstance(channels, Mapping):
            raise ValueError(f"the notification template has no {kind.value} copy")
        expected = (
            (DeliveryChannel.EMAIL,)
            if kind is NotificationKind.INVITE
            else (DeliveryChannel.PUSH, DeliveryChannel.EMAIL)
        )
        for channel in expected:
            entry = channels.get(channel.value)
            if not isinstance(entry, Mapping):
                raise ValueError(
                    f"the notification template has no {kind.value} {channel.value} copy"
                )
            key = "subject" if channel is DeliveryChannel.EMAIL else "title"
            for field in (key, "body"):
                text = entry.get(field)
                if not isinstance(text, str) or not text.strip():
                    raise ValueError(
                        f"the {kind.value} {channel.value} copy has no {field}"
                    )
                if len(text) > 4000:
                    raise ValueError(
                        f"the {kind.value} {channel.value} {field} is too long"
                    )
    return NotificationTemplates(entries=kinds)


# -- Quiet hours --------------------------------------------------------------


def _seconds_of_day(value: str) -> int:
    parts = value.split(":")
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = int(parts[2]) if len(parts) == 3 else 0
    return hours * 3600 + minutes * 60 + seconds


def _zone(time_zone: str) -> ZoneInfo | None:
    try:
        return ZoneInfo(time_zone)
    except (ValueError, ZoneInfoNotFoundError):
        return None


def _is_valid_local(naive: datetime, zone: ZoneInfo) -> bool:
    local = naive.replace(tzinfo=zone)
    return local.astimezone(UTC).astimezone(zone).replace(tzinfo=None) == naive


def _resolve_local(day: date, seconds_of_day: int, zone: ZoneInfo) -> datetime:
    hours, remainder = divmod(seconds_of_day, 3600)
    minutes, seconds = divmod(remainder, 60)
    naive = datetime.combine(day, time(hours, minutes, seconds))
    while not _is_valid_local(naive, zone):
        naive += timedelta(minutes=1)
        if naive - datetime.combine(day, time()) > _MAX_SKIP:
            raise ValueError("no valid local time after the daylight-saving gap")
    return naive.replace(tzinfo=zone, fold=0).astimezone(UTC)


def _window(
    day: date, start_seconds: int, end_seconds: int, zone: ZoneInfo
) -> tuple[datetime, datetime] | None:
    if start_seconds == end_seconds:
        return None
    start = _resolve_local(day, start_seconds, zone)
    end_day = day + timedelta(days=1) if start_seconds > end_seconds else day
    end = _resolve_local(end_day, end_seconds, zone)
    return start, end


def quiet_window(
    *,
    quiet_start: str | None,
    quiet_end: str | None,
    time_zone: str,
    now: datetime,
) -> tuple[datetime, datetime] | None:
    """Return the owner's active quiet window at ``now``, or ``None``.

    The start is inclusive and the end exclusive. A malformed stored value, a
    missing boundary, an unknown zone, or equal bounds applies no quiet period,
    so corrupt data never silently holds every notice.
    """
    if not quiet_start or not quiet_end:
        return None
    try:
        start_seconds = _seconds_of_day(quiet_start)
        end_seconds = _seconds_of_day(quiet_end)
    except (IndexError, ValueError):
        return None
    if (
        not _CLOCK_PATTERN.match(quiet_start)
        or not _CLOCK_PATTERN.match(quiet_end)
        or start_seconds == end_seconds
    ):
        return None

    zone = _zone(time_zone)
    if zone is None:
        return None

    instant = now if now.tzinfo is not None else now.replace(tzinfo=UTC)
    local_day = instant.astimezone(zone).date()
    # An overnight window may have started on the previous local day.
    for day in (local_day, local_day - timedelta(days=1)):
        window = _window(day, start_seconds, end_seconds, zone)
        if window is not None and window[0] <= instant < window[1]:
            return window
    return None


# -- Tables the notification job reads ---------------------------------------
#
# The worker runs no DDL; these declarations mirror the entity definitions in
# docs/Umbra/schema.md so the test harness can build the same shape offline. The
# Alembic migrations under services/api own the production tables.

NOTIFICATION_METADATA = MetaData()

_USERS = Table(
    "users",
    NOTIFICATION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("email", String(320), nullable=False),
    Column("time_zone", String(64), nullable=False),
)

_NOTIFICATION_PREFERENCES = Table(
    "notification_preferences",
    NOTIFICATION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id"), nullable=False),
    Column("digest_hour", Integer, nullable=False),
    Column("channels", String(8), nullable=False),
    Column("quiet_start", String(8), nullable=True),
    Column("quiet_end", String(8), nullable=True),
)

# A digest notification reads the digest the builder already persisted; the
# delivery job sends a link, never the items themselves. The declarations mirror
# docs/Umbra/schema.md like the two tables above (FEAT-012, Screen 27).
_DIGESTS = Table(
    "digests",
    NOTIFICATION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), nullable=False),
    Column("period_start", DateTime(timezone=True), nullable=False),
    Column("period_end", DateTime(timezone=True), nullable=False),
    Column("generated_at", DateTime(timezone=True), nullable=False),
    Column("state", String(16), nullable=False),
    Column("delivered_at", DateTime(timezone=True), nullable=True),
)

_DIGEST_ITEMS = Table(
    "digest_items",
    NOTIFICATION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("digest_id", String(36), ForeignKey("digests.id"), nullable=False),
    Column("category", String(24), nullable=False),
    Column("target_type", String(16), nullable=False),
    Column("target_id", String(36), nullable=False),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
)


@dataclass(frozen=True, slots=True)
class NotificationContext:
    """The owner data one delivery needs."""

    user_id: str
    email: str
    time_zone: str
    channels: NotificationChannel
    quiet_start: str | None
    quiet_end: str | None


class NotificationRepository:
    """Read the preference and account rows for one notification."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_user(self, user_id: str) -> Mapping[str, Any] | None:
        result = await self._session.execute(
            select(_USERS.c.email, _USERS.c.time_zone).where(_USERS.c.id == user_id)
        )
        return result.mappings().first()

    async def get_preference(self, user_id: str) -> Mapping[str, Any] | None:
        result = await self._session.execute(
            select(_NOTIFICATION_PREFERENCES).where(
                _NOTIFICATION_PREFERENCES.c.user_id == user_id
            )
        )
        return result.mappings().first()

    async def get_digest(
        self, *, user_id: str, digest_id: str
    ) -> Mapping[str, Any] | None:
        """Read one owner-scoped digest; another owner's digest is not visible."""
        result = await self._session.execute(
            select(_DIGESTS.c.id, _DIGESTS.c.user_id, _DIGESTS.c.state).where(
                _DIGESTS.c.id == digest_id,
                _DIGESTS.c.user_id == user_id,
            )
        )
        return result.mappings().first()

    async def count_digest_items(self, digest_id: str) -> int:
        """Count the items a digest lists; an itemless digest is never sent."""
        result = await self._session.execute(
            select(func.count()).select_from(_DIGEST_ITEMS).where(
                _DIGEST_ITEMS.c.digest_id == digest_id
            )
        )
        return int(result.scalar_one())

    async def mark_digest_delivered(
        self, *, digest_id: str, user_id: str, delivered_at: datetime
    ) -> None:
        """Record the channel delivery, never flipping a failed build to failed."""
        await self._session.execute(
            update(_DIGESTS)
            .where(
                _DIGESTS.c.id == digest_id,
                _DIGESTS.c.user_id == user_id,
                _DIGESTS.c.state != "failed",
            )
            .values(state="delivered", delivered_at=delivered_at)
        )


# -- Receipts -----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DeliveryReceipt:
    """The outcome of one delivery attempt, or the reason none was attempted.

    Only pseudonymous identifiers, the channel, the status, and a fixed reason
    are carried. The recipient address, title, body, and template variables never
    enter a receipt (``services/workers/AGENTS.md``).
    """

    id: str
    notification_id: str
    kind: NotificationKind
    user_id: str
    channel: DeliveryChannel | None
    status: DeliveryStatus
    attempted_at: datetime
    provider_message_id: str | None = None
    reason: DeliveryReason | None = None
    deliver_after: datetime | None = None


ReceiptSink = Callable[[DeliveryReceipt], None]


def _log_receipt(receipt: DeliveryReceipt) -> None:
    logging.getLogger("workers.notifications").info(
        "notification delivery receipt",
        extra={
            "receiptId": receipt.id,
            "notificationId": receipt.notification_id,
            "notificationKind": receipt.kind.value,
            "userId": receipt.user_id,
            "channel": None if receipt.channel is None else receipt.channel.value,
            "status": receipt.status.value,
            "reason": None if receipt.reason is None else receipt.reason.value,
            "providerMessageId": receipt.provider_message_id,
            "deliverAfter": (
                None if receipt.deliver_after is None else receipt.deliver_after.isoformat()
            ),
        },
    )


# -- Failure bookkeeping ------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Failure:
    reason: DeliveryReason
    retryable: bool


def _validate[PayloadT: BaseModel](
    model: type[PayloadT], payload: Mapping[str, Any]
) -> PayloadT:
    try:
        return model.model_validate(dict(payload))
    except ValidationError as exc:
        raise TerminalJobError("the job payload does not match the declared shape") from exc


# -- Handler ------------------------------------------------------------------


class NotificationJobs:
    """The delivery handler for the notification topic."""

    def __init__(
        self,
        *,
        settings: NotificationJobSettings,
        database: Database,
        guard: EffectKeyGuard,
        scheduler: JobScheduler,
        push: PushClient | None = None,
        email: EmailClient | None = None,
        templates: NotificationTemplates | None = None,
        receipt_sink: ReceiptSink | None = None,
        clock: Callable[[], datetime] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings
        self._database = database
        self._guard = guard
        self._scheduler = scheduler
        self._push = push
        self._email = email
        self._templates = templates or load_templates()
        self._receipt_sink = receipt_sink or _log_receipt
        self._clock = clock or (lambda: datetime.now(UTC))
        self._logger = logger or logging.getLogger("workers.notifications")

    def handlers(self) -> Mapping[str, Callable[[Envelope], Any]]:
        """The topic-to-handler mapping the process wires into its registry."""
        return {NOTIFICATION_DELIVERY_TOPIC: self.handle_delivery}

    async def handle_delivery(self, envelope: Envelope) -> None:
        """Deliver one queued notification (FEAT-003, NFR-004)."""
        payload = _validate(NotificationDeliveryPayload, envelope.payload)

        if payload.kind is NotificationKind.INVITE:
            await self._deliver_invite(envelope, payload)
            return

        if payload.kind is NotificationKind.DIGEST:
            if not await self._digest_is_deliverable(payload):
                return

        context = await self._read_context(payload.user_id)
        channels = self._channels(context.channels)
        if not channels:
            self._record(
                payload,
                channel=None,
                status=DeliveryStatus.SUPPRESSED,
                reason=DeliveryReason.CHANNELS_OFF,
            )
            self._logger.info(
                "notification suppressed by preference",
                extra={
                    "jobId": envelope.job_id,
                    "notificationId": payload.notification_id,
                    "notificationKind": payload.kind.value,
                    "userId": payload.user_id,
                    "reason": DeliveryReason.CHANNELS_OFF.value,
                },
            )
            return

        if payload.urgent or payload.kind in _QUIET_HOURS_BYPASS:
            window = None
        else:
            window = quiet_window(
                quiet_start=context.quiet_start,
                quiet_end=context.quiet_end,
                time_zone=context.time_zone,
                now=self._clock(),
            )
        if window is not None:
            await self._defer(envelope, payload, channels, window)
            return

        effect_key = self._effect_key(payload)
        claim = await self._guard.claim(effect_key)
        if claim.duplicate:
            self._logger.info(
                "duplicate notification acknowledged",
                extra={
                    "jobId": envelope.job_id,
                    "notificationId": payload.notification_id,
                    "result": claim.result,
                },
            )
            return

        variables = dict(payload.variables)
        if payload.kind is NotificationKind.DIGEST:
            # The digest always opens Screen 27; the copy carries no item text.
            variables.setdefault("link", self._settings.digest_link)
            payload.data.setdefault("digestId", payload.digest_id or "")
            payload.data.setdefault("route", "/digest")
            payload.data.setdefault("link", self._settings.digest_link)

        try:
            await self._deliver(envelope, payload, context, channels, variables)
        except RetryableJobError:
            await self._guard.release(effect_key)
            raise
        except TerminalJobError as exc:
            await self._guard.complete(effect_key, "failed:terminal")
            raise exc
        if payload.kind is NotificationKind.DIGEST:
            await self._mark_digest_delivered(payload)
        await self._guard.complete(effect_key, "sent")

    async def _deliver_invite(
        self, envelope: Envelope, payload: NotificationDeliveryPayload
    ) -> None:
        if not payload.email_to:
            raise TerminalJobError("an invite needs an email destination")
        if self._email is None:
            raise TerminalJobError("the email channel is not configured")

        effect_key = self._effect_key(payload)
        claim = await self._guard.claim(effect_key)
        if claim.duplicate:
            self._logger.info(
                "duplicate invite acknowledged",
                extra={
                    "jobId": envelope.job_id,
                    "notificationId": payload.notification_id,
                    "result": claim.result,
                },
            )
            return

        # The recipient is not the owner: the inviter's channels and quiet hours
        # do not apply, and the invite is the notice the inviter chose to send.
        try:
            failure = await self._try_channel(
                payload,
                DeliveryChannel.EMAIL,
                variables=payload.variables,
                destination=payload.email_to,
                timeout_seconds=self._settings.email_timeout_seconds,
            )
            if failure is not None:
                self._raise_for(failure)
        except RetryableJobError:
            await self._guard.release(effect_key)
            raise
        except TerminalJobError as exc:
            await self._guard.complete(effect_key, "failed:terminal")
            raise exc
        await self._guard.complete(effect_key, "sent")
        self._logger.info(
            "invite delivered",
            extra={
                "jobId": envelope.job_id,
                "notificationId": payload.notification_id,
                "userId": payload.user_id,
                "channel": DeliveryChannel.EMAIL.value,
                "status": DeliveryStatus.SENT.value,
            },
        )

    async def _read_context(self, user_id: str) -> NotificationContext:
        async with self._database.session_scope() as session:
            repository = NotificationRepository(session)
            user = await repository.get_user(user_id)
            if user is None:
                raise TerminalJobError("the notification owner does not exist")
            preference = await repository.get_preference(user_id)
        if preference is None:
            channels = self._settings.default_channels
            quiet_start = None
            quiet_end = None
        else:
            try:
                channels = NotificationChannel(str(preference["channels"]))
            except ValueError as exc:
                raise TerminalJobError(
                    "the stored notification preference is invalid"
                ) from exc
            quiet_start = preference["quiet_start"]
            quiet_end = preference["quiet_end"]
        return NotificationContext(
            user_id=user_id,
            email=str(user["email"]),
            time_zone=str(user["time_zone"]),
            channels=channels,
            quiet_start=quiet_start,
            quiet_end=quiet_end,
        )

    async def _digest_is_deliverable(
        self, payload: NotificationDeliveryPayload
    ) -> bool:
        """Confirm the digest exists, belongs to the owner, and lists an item.

        A failed build and a period with no activity both send nothing
        (FEAT-012); the digest stays readable in the app either way, and a failed
        build is never flipped to delivered by a notification attempt.
        """
        if payload.digest_id is None:
            raise TerminalJobError("the digest notification names no digest")
        async with self._database.session_scope() as session:
            repository = NotificationRepository(session)
            digest = await repository.get_digest(
                user_id=payload.user_id, digest_id=payload.digest_id
            )
            if digest is None:
                raise TerminalJobError("the digest notification names no digest")
            if str(digest["state"]) == "failed":
                self._suppress_digest(
                    payload,
                    DeliveryReason.DIGEST_FAILED,
                    "a failed digest is never delivered",
                )
                return False
            items = await repository.count_digest_items(payload.digest_id)
        if items == 0:
            self._suppress_digest(
                payload,
                DeliveryReason.DIGEST_EMPTY,
                "an empty digest is never delivered",
            )
            return False
        return True

    def _suppress_digest(
        self,
        payload: NotificationDeliveryPayload,
        reason: DeliveryReason,
        message: str,
    ) -> None:
        self._record(
            payload,
            channel=None,
            status=DeliveryStatus.SUPPRESSED,
            reason=reason,
        )
        self._logger.info(
            message,
            extra={
                "notificationId": payload.notification_id,
                "notificationKind": payload.kind.value,
                "userId": payload.user_id,
                "digestId": payload.digest_id,
                "reason": reason.value,
            },
        )

    async def _mark_digest_delivered(
        self, payload: NotificationDeliveryPayload
    ) -> None:
        """Stamp the delivery time after a channel accepts the digest.

        A delivery failure raises before this point, so the digest is never
        marked delivered for an attempt the provider refused. The stamp is
        best-effort: the push or email has already left, and a database hiccup
        must not re-send it.
        """
        if payload.digest_id is None:
            return
        try:
            async with self._database.session_scope() as session:
                await NotificationRepository(session).mark_digest_delivered(
                    digest_id=payload.digest_id,
                    user_id=payload.user_id,
                    delivered_at=self._clock(),
                )
        except Exception as exc:
            self._logger.warning(
                "digest delivery time was not recorded",
                extra={
                    "notificationId": payload.notification_id,
                    "digestId": payload.digest_id,
                    "errorType": type(exc).__name__,
                },
            )

    async def _defer(
        self,
        envelope: Envelope,
        payload: NotificationDeliveryPayload,
        channels: list[DeliveryChannel],
        window: tuple[datetime, datetime],
    ) -> None:
        """Hold a non-urgent notice and re-queue the same job for window end."""
        end = window[1]
        now = self._clock()
        instant = now if now.tzinfo is not None else now.replace(tzinfo=UTC)
        delay = max(0.0, (end - instant).total_seconds())
        for channel in channels:
            self._record(
                payload,
                channel=channel,
                status=DeliveryStatus.HELD,
                reason=DeliveryReason.QUIET_HOURS,
                deliver_after=end,
            )
        try:
            await self._scheduler.enqueue(
                NOTIFICATION_DELIVERY_TOPIC, envelope, delay_seconds=delay
            )
        except Exception as exc:
            # The notice is safe in the app; retry so the deferred job exists.
            raise RetryableJobError("the quiet-hours deferral was not scheduled") from exc
        self._logger.info(
            "notification deferred for quiet hours",
            extra={
                "jobId": envelope.job_id,
                "notificationId": payload.notification_id,
                "notificationKind": payload.kind.value,
                "userId": payload.user_id,
                "deliverAfter": end.isoformat(),
            },
        )

    async def _deliver(
        self,
        envelope: Envelope,
        payload: NotificationDeliveryPayload,
        context: NotificationContext,
        channels: list[DeliveryChannel],
        variables: Mapping[str, str],
    ) -> None:
        if channels == [DeliveryChannel.PUSH, DeliveryChannel.EMAIL]:
            push_failure = await self._try_channel(
                payload,
                DeliveryChannel.PUSH,
                variables=variables,
                destination=context.user_id,
                timeout_seconds=self._settings.push_timeout_seconds,
            )
            if push_failure is None:
                self._log_delivered(envelope, payload, DeliveryChannel.PUSH)
                return
            email_failure = await self._try_channel(
                payload,
                DeliveryChannel.EMAIL,
                variables=variables,
                destination=context.email,
                timeout_seconds=self._settings.email_timeout_seconds,
            )
            if email_failure is None:
                self._log_delivered(envelope, payload, DeliveryChannel.EMAIL)
                return
            failure = (
                push_failure if push_failure.retryable else email_failure
            )
            self._raise_for(failure)
            return

        channel = channels[0]
        destination = (
            context.user_id
            if channel is DeliveryChannel.PUSH
            else context.email
        )
        timeout = (
            self._settings.push_timeout_seconds
            if channel is DeliveryChannel.PUSH
            else self._settings.email_timeout_seconds
        )
        failure = await self._try_channel(
            payload,
            channel,
            variables=variables,
            destination=destination,
            timeout_seconds=timeout,
        )
        if failure is not None:
            self._raise_for(failure)
        self._log_delivered(envelope, payload, channel)

    def _log_delivered(
        self,
        envelope: Envelope,
        payload: NotificationDeliveryPayload,
        channel: DeliveryChannel,
    ) -> None:
        self._logger.info(
            "notification delivered",
            extra={
                "jobId": envelope.job_id,
                "notificationId": payload.notification_id,
                "notificationKind": payload.kind.value,
                "userId": payload.user_id,
                "channel": channel.value,
                "status": DeliveryStatus.SENT.value,
            },
        )

    async def _try_channel(
        self,
        payload: NotificationDeliveryPayload,
        channel: DeliveryChannel,
        *,
        variables: Mapping[str, str],
        destination: str,
        timeout_seconds: float,
    ) -> _Failure | None:
        """Attempt one channel and return its failure, if any."""
        try:
            await self._attempt(
                payload,
                channel=channel,
                variables=variables,
                destination=destination,
                timeout_seconds=timeout_seconds,
            )
        except _AttemptFailure as exc:
            return exc.failure
        return None

    async def _attempt(
        self,
        payload: NotificationDeliveryPayload,
        *,
        channel: DeliveryChannel,
        variables: Mapping[str, str],
        destination: str,
        timeout_seconds: float,
    ) -> None:
        copy = self._templates.render(payload.kind, channel, variables)
        if channel is DeliveryChannel.PUSH:
            client = self._push
            if client is None:
                self._record(
                    payload,
                    channel=channel,
                    status=DeliveryStatus.FAILED,
                    reason=DeliveryReason.CLIENT_UNAVAILABLE,
                )
                raise _AttemptFailure(
                    _Failure(
                        reason=DeliveryReason.CLIENT_UNAVAILABLE,
                        retryable=False,
                    )
                )
            message = PushMessage(
                user_id=destination,
                title=copy.title,
                body=copy.body,
                data=dict(payload.data),
            )
        else:
            client = self._email
            if client is None:
                self._record(
                    payload,
                    channel=channel,
                    status=DeliveryStatus.FAILED,
                    reason=DeliveryReason.CLIENT_UNAVAILABLE,
                )
                raise _AttemptFailure(
                    _Failure(
                        reason=DeliveryReason.CLIENT_UNAVAILABLE,
                        retryable=False,
                    )
                )
            message = EmailMessage(to=destination, subject=copy.title, text=copy.body)

        try:
            async with asyncio.timeout(timeout_seconds):
                provider_message_id = await client.send(message)
        except DeliveryRejected:
            reason = DeliveryReason.DELIVERY_REJECTED
            self._record(
                payload,
                channel=channel,
                status=DeliveryStatus.FAILED,
                reason=reason,
            )
            raise _AttemptFailure(_Failure(reason=reason, retryable=False)) from None
        except TimeoutError:
            reason = DeliveryReason.TIMEOUT
            self._record(
                payload,
                channel=channel,
                status=DeliveryStatus.FAILED,
                reason=reason,
            )
            raise _AttemptFailure(_Failure(reason=reason, retryable=True)) from None
        except Exception as exc:
            # A transient provider error (timeout, rate limit, 5xx) is retryable;
            # the provider's message never enters a receipt or a log line.
            self._logger.warning(
                "notification delivery failed",
                extra={
                    "notificationId": payload.notification_id,
                    "channel": channel.value,
                    "errorType": type(exc).__name__,
                },
            )
            reason = DeliveryReason.DELIVERY_FAILED
            self._record(
                payload,
                channel=channel,
                status=DeliveryStatus.FAILED,
                reason=reason,
            )
            raise _AttemptFailure(_Failure(reason=reason, retryable=True)) from None

        self._record(
            payload,
            channel=channel,
            status=DeliveryStatus.SENT,
            provider_message_id=provider_message_id,
        )

    @staticmethod
    def _raise_for(failure: _Failure) -> None:
        if failure.retryable:
            raise RetryableJobError(f"notification delivery failed: {failure.reason.value}")
        raise TerminalJobError(f"notification delivery rejected: {failure.reason.value}")

    def _channels(self, preference: NotificationChannel) -> list[DeliveryChannel]:
        if preference is NotificationChannel.PUSH:
            return [DeliveryChannel.PUSH]
        if preference is NotificationChannel.EMAIL:
            return [DeliveryChannel.EMAIL]
        if preference is NotificationChannel.BOTH:
            # ``both`` allows email as the fallback, not a duplicate on success.
            return [DeliveryChannel.PUSH, DeliveryChannel.EMAIL]
        return []

    def _record(
        self,
        payload: NotificationDeliveryPayload,
        *,
        channel: DeliveryChannel | None,
        status: DeliveryStatus,
        reason: DeliveryReason | None = None,
        provider_message_id: str | None = None,
        deliver_after: datetime | None = None,
    ) -> None:
        self._receipt_sink(
            DeliveryReceipt(
                id=str(uuid4()),
                notification_id=payload.notification_id,
                kind=payload.kind,
                user_id=payload.user_id,
                channel=channel,
                status=status,
                attempted_at=self._clock(),
                provider_message_id=provider_message_id,
                reason=reason,
                deliver_after=deliver_after,
            )
        )

    @staticmethod
    def _effect_key(payload: NotificationDeliveryPayload) -> str:
        return f"notifications:deliver:{payload.notification_id}"


class _AttemptFailure(Exception):
    """Internal signal carrying the classified failure for one channel."""

    def __init__(self, failure: _Failure) -> None:
        super().__init__(failure.reason.value)
        self.failure = failure


__all__ = [
    "NOTIFICATION_DELIVERY_TOPIC",
    "NOTIFICATION_METADATA",
    "DeliveryChannel",
    "DeliveryReason",
    "DeliveryReceipt",
    "DeliveryStatus",
    "EmailClient",
    "EmailMessage",
    "JobScheduler",
    "NotificationChannel",
    "NotificationContext",
    "NotificationCopy",
    "NotificationDeliveryPayload",
    "NotificationJobSettings",
    "NotificationJobs",
    "NotificationKind",
    "NotificationRepository",
    "NotificationTemplates",
    "PushClient",
    "PushMessage",
    "load_templates",
    "quiet_window",
]
