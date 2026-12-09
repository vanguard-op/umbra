"""Digest build, quiet-hour hold, and retention (FEAT-012, Screen 27, NFR-042).

The digest builder is the asynchronous half of the Notification Service
(``docs/Umbra/architecture.md``). It closes one period at an owner's chosen
digest hour in the owner's IANA time zone, records the period's pending
approvals, resolved threads, executed actions, and unfinished work as
DigestItem rows, and leaves the digest readable in the app before any delivery
(``docs/Umbra/schema.md``).

A digest is built in two commits. The first writes a failed digest marker with no
items; the second inserts the ordered items and moves the marker to held or
delivered. A crash or a read error between them therefore leaves either the marker
or the complete digest, never a partial one. The failed marker is what
``POST /v1/digests/retry`` accepts, and the retry rebuilds the same digest id.

A digest whose period held no activity builds nothing. A digest hour inside the
owner's quiet window is built and held; a release job moves it to delivered when
the window ends. Every digest that reaches delivered publishes one notification
job carrying its identifier and the /digest link, so the notification handler
applies the owner's channels and quiet hours (FEAT-012, Screen 27). History older
than the configured retention window (90 days, NFR-042) is pruned with its items.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from pydantic.alias_generators import to_camel
from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    delete,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession

from workers.db import Database
from workers.envelope import Envelope
from workers.idempotency import EffectKeyGuard
from workers.jobs.notifications import (
    NOTIFICATION_DELIVERY_TOPIC,
    JobScheduler,
    NotificationKind,
    quiet_window,
)
from workers.retry import RetryableJobError, TerminalJobError

DIGEST_SCHEDULE_TOPIC = "digests.schedule"
DIGEST_BUILD_TOPIC = "digests.build"
DIGEST_REBUILD_TOPIC = "digests.rebuild"
DIGEST_RELEASE_TOPIC = "digests.release"

_MAX_SKIP = timedelta(days=2)
_LOGGER = logging.getLogger("workers.digests")


# -- Vocabulary ---------------------------------------------------------------


class DigestState(StrEnum):
    """Delivery state from ``docs/Umbra/schema.md``."""

    HELD = "held"
    DELIVERED = "delivered"
    FAILED = "failed"


class DigestItemCategory(StrEnum):
    """What one item reports (FEAT-012, Screen 27)."""

    RESOLVED_THREAD = "resolved_thread"
    EXECUTED_ACTION = "executed_action"
    PENDING_APPROVAL = "pending_approval"
    UNFINISHED = "unfinished"


class DigestTargetType(StrEnum):
    """The entity class an item opens."""

    THREAD = "thread"
    ACTION = "action"


# Pending approvals lead, oldest first. Resolved threads, executed actions, and
# unfinished work follow, newest first within each category (schema.md).
_CATEGORY_ORDER: tuple[DigestItemCategory, ...] = (
    DigestItemCategory.PENDING_APPROVAL,
    DigestItemCategory.RESOLVED_THREAD,
    DigestItemCategory.EXECUTED_ACTION,
    DigestItemCategory.UNFINISHED,
)


# -- Inbound payloads ---------------------------------------------------------


class _CamelModel(BaseModel):
    """A worker payload whose JSON names are the camelCase the API publishes."""

    model_config = ConfigDict(extra="forbid", alias_generator=to_camel, populate_by_name=True)


class DigestSchedulePayload(_CamelModel):
    """One hourly scheduling tick; an external trigger publishes it."""

    tick_at: datetime | None = None


class DigestBuildPayload(_CamelModel):
    """One scheduled period to build for its owner."""

    user_id: str = Field(min_length=1, max_length=36)
    period_start: datetime
    period_end: datetime

    @model_validator(mode="after")
    def _period_is_forward(self) -> DigestBuildPayload:
        if self.period_end <= self.period_start:
            raise ValueError("periodEnd must be after periodStart")
        return self


class DigestRebuildPayload(DigestBuildPayload):
    """One request from the API to rebuild a failed digest."""

    digest_id: str = Field(min_length=1, max_length=36)
    reason: str = Field(default="retry", max_length=32)


class DigestReleasePayload(_CamelModel):
    """The held digest whose quiet window has ended."""

    digest_id: str = Field(min_length=1, max_length=36)
    user_id: str = Field(min_length=1, max_length=36)


# -- Tables the digest job reads and writes -----------------------------------
#
# Workers run no DDL. These declarations mirror the entity definitions in
# docs/Umbra/schema.md so the test harness can build the same shape offline. The
# Alembic migrations under services/api own the production tables.

DIGEST_METADATA = MetaData()

_USERS = Table(
    "users",
    DIGEST_METADATA,
    Column("id", String(36), primary_key=True),
    Column("email", String(320), nullable=False),
    Column("time_zone", String(64), nullable=False),
)

_NOTIFICATION_PREFERENCES = Table(
    "notification_preferences",
    DIGEST_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), nullable=False),
    Column("digest_hour", Integer, nullable=False),
    Column("channels", String(8), nullable=False),
    Column("quiet_start", String(8), nullable=True),
    Column("quiet_end", String(8), nullable=True),
)

_THREADS = Table(
    "threads",
    DIGEST_METADATA,
    Column("id", String(36), primary_key=True),
    Column("kind", String(24), nullable=False),
    Column("status", String(16), nullable=False),
    Column("pause_causes", JSON, nullable=False),
    Column("paused_by_user_id", String(36), nullable=True),
    Column("paused_at", DateTime(timezone=True), nullable=True),
    Column("disclosure_state", String(16), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("last_message_at", DateTime(timezone=True), nullable=False),
    Column("closed_at", DateTime(timezone=True), nullable=True),
)

_THREAD_PARTICIPANTS = Table(
    "thread_participants",
    DIGEST_METADATA,
    Column("id", String(36), primary_key=True),
    Column("thread_id", String(36), nullable=False),
    Column("user_id", String(36), nullable=False),
    Column("role", String(16), nullable=False),
    Column("joined_at", DateTime(timezone=True), nullable=False),
)

_ACTIONS = Table(
    "actions",
    DIGEST_METADATA,
    Column("id", String(36), primary_key=True),
    Column("thread_id", String(36), nullable=False),
    Column("owner_user_id", String(36), nullable=False),
    Column("category", String(24), nullable=False),
    Column("target_service", String(16), nullable=False),
    Column("description", String(500), nullable=False),
    Column("risk_level", String(8), nullable=False),
    Column("status", String(24), nullable=False),
    Column("failure_reason", String(300), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("executed_at", DateTime(timezone=True), nullable=True),
)

_APPROVALS = Table(
    "approvals",
    DIGEST_METADATA,
    Column("id", String(36), primary_key=True),
    Column("action_id", String(36), nullable=False),
    Column("owner_user_id", String(36), nullable=False),
    Column("status", String(16), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("decided_at", DateTime(timezone=True), nullable=True),
)

_DIGESTS = Table(
    "digests",
    DIGEST_METADATA,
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
    DIGEST_METADATA,
    Column("id", String(36), primary_key=True),
    Column("digest_id", String(36), nullable=False),
    Column("category", String(24), nullable=False),
    Column("target_type", String(16), nullable=False),
    Column("target_id", String(36), nullable=False),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
)


# -- Settings -----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DigestJobSettings:
    """The retention window the digest history keeps (NFR-042)."""

    retention_days: int = 90


# -- Zoned time ---------------------------------------------------------------


def _as_utc(value: datetime) -> datetime:
    """Return a declared UTC instant even when the driver drops its offset."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _zone(time_zone: str) -> ZoneInfo | None:
    """Resolve the owner's IANA zone; an unknown zone schedules nothing."""
    try:
        return ZoneInfo(time_zone)
    except ValueError, ZoneInfoNotFoundError:
        return None


def _is_valid_local(naive: datetime, zone: ZoneInfo) -> bool:
    local = naive.replace(tzinfo=zone)
    return local.astimezone(UTC).astimezone(zone).replace(tzinfo=None) == naive


def _resolve_local(day: date, seconds_of_day: int, zone: ZoneInfo) -> datetime:
    """Resolve a local wall-clock hour to UTC.

    A skipped clock hour advances to the first valid minute after the
    daylight-saving gap; a repeated hour stays at its first occurrence, which is
    the occurrence ``docs/Umbra/schema.md`` reads.
    """
    hours, remainder = divmod(seconds_of_day, 3600)
    minutes, seconds = divmod(remainder, 60)
    naive = datetime.combine(day, time(hours, minutes, seconds))
    while not _is_valid_local(naive, zone):
        naive += timedelta(minutes=1)
        if naive - datetime.combine(day, time()) > _MAX_SKIP:
            raise ValueError("no valid local time after the daylight-saving gap")
    return naive.replace(tzinfo=zone, fold=0).astimezone(UTC)


# -- Drafts and ordering ------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DigestItemDraft:
    """One item before it is persisted under its digest."""

    category: DigestItemCategory
    target_type: DigestTargetType
    target_id: str
    occurred_at: datetime


def order_digest_items(drafts: Sequence[DigestItemDraft]) -> list[DigestItemDraft]:
    """Order items the way the digest displays them (schema.md, Screen 27).

    Pending approvals lead, oldest first. Resolved threads, executed actions, and
    unfinished work follow in that category order, newest first within each.
    """
    grouped: dict[DigestItemCategory, list[DigestItemDraft]] = {
        category: [] for category in _CATEGORY_ORDER
    }
    for draft in drafts:
        grouped[draft.category].append(draft)
    ordered: list[DigestItemDraft] = []
    for category in _CATEGORY_ORDER:
        rows = grouped[category]
        rows.sort(
            key=lambda draft: (draft.occurred_at, draft.target_id),
            reverse=category is not DigestItemCategory.PENDING_APPROVAL,
        )
        ordered.extend(rows)
    return ordered


def _dedupe(drafts: Sequence[DigestItemDraft]) -> list[DigestItemDraft]:
    """Drop a target repeated under the same category, keeping the first."""
    seen: set[tuple[DigestItemCategory, DigestTargetType, str]] = set()
    unique: list[DigestItemDraft] = []
    for draft in drafts:
        key = (draft.category, draft.target_type, draft.target_id)
        if key in seen:
            continue
        seen.add(key)
        unique.append(draft)
    return unique


# -- Trigger ------------------------------------------------------------------


def _schedule_envelope(tick: datetime) -> Envelope:
    """Build the deterministic hourly tick envelope for ``tick``.

    The timestamp is rounded to its hour so two processes booting in the same
    hour publish the same queue member and the queue keeps one tick.
    """
    instant = _as_utc(tick).replace(minute=0, second=0, microsecond=0)
    job_id = f"digest-schedule:{instant.isoformat()}"
    return Envelope(
        job_id=job_id,
        topic=DIGEST_SCHEDULE_TOPIC,
        attempt=1,
        correlation_id=job_id,
        occurred_at=instant,
        payload={"tickAt": instant.isoformat()},
    )


async def enqueue_digest_tick(
    scheduler: JobScheduler, *, now: datetime | None = None
) -> None:
    """Seed the hourly digest trigger when the worker boots.

    A queue outage is logged rather than failing the whole worker boot: the other
    topics keep running and the next boot seeds the tick again.
    """
    instant = _as_utc(now or datetime.now(UTC))
    try:
        await scheduler.enqueue(DIGEST_SCHEDULE_TOPIC, _schedule_envelope(instant))
    except Exception:
        _LOGGER.warning("digest schedule tick was not seeded")


# -- Persisted rows -----------------------------------------------------------


def _validate[PayloadT: BaseModel](model: type[PayloadT], payload: Mapping[str, Any]) -> PayloadT:
    try:
        return model.model_validate(dict(payload))
    except ValidationError as exc:
        raise TerminalJobError("the job payload does not match the declared shape") from exc


@dataclass(frozen=True, slots=True)
class _OwnerContext:
    time_zone: str
    channels: str
    quiet_start: str | None
    quiet_end: str | None


class DigestJobs:
    """Build, hold, release, and prune the owner activity digest."""

    def __init__(
        self,
        *,
        settings: DigestJobSettings,
        database: Database,
        guard: EffectKeyGuard,
        scheduler: JobScheduler,
        clock: Callable[[], datetime] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings
        self._database = database
        self._guard = guard
        self._scheduler = scheduler
        self._clock = clock or (lambda: datetime.now(UTC))
        self._logger = logger or _LOGGER

    def handlers(self) -> Mapping[str, Callable[[Envelope], Any]]:
        """The topic-to-handler mapping the process wires into its registry."""
        return {
            DIGEST_SCHEDULE_TOPIC: self.handle_schedule,
            DIGEST_BUILD_TOPIC: self.handle_build,
            DIGEST_REBUILD_TOPIC: self.handle_rebuild,
            DIGEST_RELEASE_TOPIC: self.handle_release,
        }

    # -- Trigger ----------------------------------------------------------

    async def handle_schedule(self, envelope: Envelope) -> None:
        """Find the owners whose digest hour has arrived and queue their build.

        The trigger runs one tick per hour. Pruning runs on the same tick, so the
        retention sweep needs no separate schedule (NFR-042). The tick queues its
        successor at the next hour boundary, and boot seeds the first tick, so no
        external cron is required.
        """
        _validate(DigestSchedulePayload, envelope.payload)
        now = self._clock()
        await self.prune_expired(now)

        async with self._database.session_scope() as session:
            rows = (
                (
                    await session.execute(
                        select(
                            _NOTIFICATION_PREFERENCES.c.user_id,
                            _NOTIFICATION_PREFERENCES.c.digest_hour,
                            _USERS.c.time_zone,
                        ).join(
                            _USERS,
                            _USERS.c.id == _NOTIFICATION_PREFERENCES.c.user_id,
                        )
                    )
                )
                .mappings()
                .all()
            )

        queued = 0
        for row in rows:
            user_id = str(row["user_id"])
            zone = _zone(str(row["time_zone"]))
            if zone is None:
                continue
            try:
                hour = int(row["digest_hour"])
            except TypeError, ValueError:
                continue
            if not 0 <= hour <= 23:
                continue
            local_day = now.astimezone(zone).date()
            try:
                period_end = _resolve_local(local_day, hour * 3600, zone)
                period_start = _resolve_local(local_day - timedelta(days=1), hour * 3600, zone)
            except ValueError:
                self._logger.warning(
                    "digest period could not be resolved",
                    extra={"userId": user_id, "timeZone": str(row["time_zone"])},
                )
                continue
            if now < period_end:
                continue
            if await self._has_digest_for_period(user_id, period_end):
                continue
            await self._enqueue_build(
                user_id=user_id,
                period_start=period_start,
                period_end=period_end,
                occurred_at=now,
            )
            queued += 1

        self._logger.info(
            "digest schedule tick",
            extra={"jobId": envelope.job_id, "ownersQueued": queued},
        )
        await self._schedule_next_tick(now)

    async def _schedule_next_tick(self, now: datetime) -> None:
        """Queue the next hourly tick on the same topic."""
        next_tick = (now + timedelta(hours=1)).replace(
            minute=0, second=0, microsecond=0
        )
        envelope = _schedule_envelope(next_tick)
        try:
            await self._scheduler.enqueue(
                DIGEST_SCHEDULE_TOPIC,
                envelope,
                delay_seconds=max(0.0, (next_tick - now).total_seconds()),
            )
        except Exception as exc:
            # The current tick already queued every due build; a lost successor
            # must retry so the trigger does not stop silently.
            raise RetryableJobError(
                "the next digest schedule tick was not queued"
            ) from exc

    async def _has_digest_for_period(self, user_id: str, period_end: datetime) -> bool:
        async with self._database.session_scope() as session:
            digest = await self._digest_for_period(session, user_id, period_end)
        return digest is not None

    async def _enqueue_build(
        self,
        *,
        user_id: str,
        period_start: datetime,
        period_end: datetime,
        occurred_at: datetime,
    ) -> None:
        job_id = f"digest-build:{user_id}:{period_end.isoformat()}"
        envelope = Envelope(
            job_id=job_id,
            topic=DIGEST_BUILD_TOPIC,
            attempt=1,
            correlation_id=job_id,
            occurred_at=occurred_at,
            payload={
                "userId": user_id,
                "periodStart": period_start.isoformat(),
                "periodEnd": period_end.isoformat(),
            },
        )
        try:
            await self._scheduler.enqueue(DIGEST_BUILD_TOPIC, envelope)
        except Exception as exc:
            raise RetryableJobError("the digest build was not queued") from exc

    # -- Build ------------------------------------------------------------

    async def handle_build(self, envelope: Envelope) -> None:
        """Build one owner period (FEAT-012)."""
        payload = _validate(DigestBuildPayload, envelope.payload)
        await self._build(
            user_id=payload.user_id,
            period_start=_as_utc(payload.period_start),
            period_end=_as_utc(payload.period_end),
            digest_id=None,
        )

    async def handle_rebuild(self, envelope: Envelope) -> None:
        """Rebuild a failed digest the API accepted for retry."""
        payload = _validate(DigestRebuildPayload, envelope.payload)
        await self._build(
            user_id=payload.user_id,
            period_start=_as_utc(payload.period_start),
            period_end=_as_utc(payload.period_end),
            digest_id=payload.digest_id,
        )

    async def _build(
        self,
        *,
        user_id: str,
        period_start: datetime,
        period_end: datetime,
        digest_id: str | None,
    ) -> None:
        effect_key = f"digests:build:{user_id}:{period_end.isoformat()}"
        claim = await self._guard.claim(effect_key)
        if claim.duplicate:
            self._logger.info(
                "duplicate digest build acknowledged",
                extra={"userId": user_id, "result": claim.result},
            )
            return

        marker_id = digest_id
        try:
            existing = await self._find_digest(user_id, period_end, digest_id)
            if existing is not None and existing["state"] == DigestState.DELIVERED.value:
                # A replay re-publishes the delivery job under the same effect
                # key, so a queue outage during the first build is recovered
                # without sending a second push or email.
                context = await self._owner_context(user_id)
                if context is None or context.channels != "none":
                    await self._enqueue_delivery(
                        digest_id=str(existing["id"]), user_id=user_id
                    )
                await self._guard.complete(effect_key, "delivered")
                return
            if existing is not None and existing["state"] == DigestState.HELD.value:
                marker_id = str(existing["id"])
                await self._release_if_due(
                    digest_id=marker_id,
                    user_id=user_id,
                    period_end=period_end,
                )
                await self._guard.complete(effect_key, "held")
                return

            marker_id = (
                str(existing["id"])
                if existing is not None
                else await self._write_failed_marker(
                    user_id=user_id,
                    period_start=period_start,
                    period_end=period_end,
                )
            )
            drafts = await self._collect_items(
                user_id=user_id, period_start=period_start, period_end=period_end
            )
            if not drafts:
                # A period with no activity builds no digest and sends nothing
                # (FEAT-012).
                await self._remove_digest(marker_id, user_id)
                await self._guard.complete(effect_key, "empty")
                return

            context = await self._owner_context(user_id)
            window = self._quiet_window_at(context, period_end)
            state = DigestState.HELD if window is not None else DigestState.DELIVERED
            delivered_at = (
                None
                if state is DigestState.HELD or context is None or context.channels == "none"
                else self._clock()
            )
            await self._finalize(
                digest_id=marker_id,
                user_id=user_id,
                drafts=drafts,
                state=state,
                delivered_at=delivered_at,
            )
            if state is DigestState.HELD:
                await self._schedule_release(
                    digest_id=marker_id,
                    user_id=user_id,
                    period_end=period_end,
                    window=window,
                )
            elif context is None or context.channels != "none":
                await self._enqueue_delivery(digest_id=marker_id, user_id=user_id)
            await self._guard.complete(effect_key, state.value)
            self._logger.info(
                "digest built",
                extra={
                    "digestId": marker_id,
                    "userId": user_id,
                    "state": state.value,
                    "itemCount": len(drafts),
                },
            )
        except TerminalJobError:
            await self._guard.release(effect_key)
            raise
        except RetryableJobError:
            await self._guard.release(effect_key)
            raise
        except Exception as exc:
            # The failed marker is the retry contract: the owner sees the failure,
            # no partial items survive, and POST /v1/digests/retry rebuilds it.
            await self._best_effort_failure(
                digest_id=marker_id,
                user_id=user_id,
                period_start=period_start,
                period_end=period_end,
            )
            await self._guard.release(effect_key)
            self._logger.warning(
                "digest build failed",
                extra={
                    "digestId": marker_id,
                    "userId": user_id,
                    "errorType": type(exc).__name__,
                },
            )
            raise RetryableJobError("the digest build failed") from exc

    async def _find_digest(
        self, user_id: str, period_end: datetime, digest_id: str | None
    ) -> Mapping[str, Any] | None:
        async with self._database.session_scope() as session:
            if digest_id is not None:
                result = (
                    (
                        await session.execute(
                            select(_DIGESTS).where(
                                _DIGESTS.c.id == digest_id,
                                _DIGESTS.c.user_id == user_id,
                            )
                        )
                    )
                    .mappings()
                    .first()
                )
                if result is not None:
                    return result
            return await self._digest_for_period(session, user_id, period_end)

    async def _digest_for_period(
        self, session: AsyncSession, user_id: str, period_end: datetime
    ) -> Mapping[str, Any] | None:
        return (
            (
                await session.execute(
                    select(_DIGESTS).where(
                        _DIGESTS.c.user_id == user_id,
                        _DIGESTS.c.period_end == period_end,
                    )
                )
            )
            .mappings()
            .first()
        )

    async def _write_failed_marker(
        self, *, user_id: str, period_start: datetime, period_end: datetime
    ) -> str:
        identifier = str(uuid4())
        async with self._database.session_scope() as session:
            await session.execute(
                insert(_DIGESTS).values(
                    id=identifier,
                    user_id=user_id,
                    period_start=period_start,
                    period_end=period_end,
                    generated_at=self._clock(),
                    state=DigestState.FAILED.value,
                    delivered_at=None,
                )
            )
        return identifier

    async def _best_effort_failure(
        self,
        *,
        digest_id: str | None,
        user_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> None:
        """Leave a retryable failed marker unless a complete digest already exists."""
        try:
            existing = await self._find_digest(user_id, period_end, digest_id)
            if existing is not None:
                if existing["state"] == DigestState.FAILED.value:
                    await self._clear_items(str(existing["id"]))
                return
            await self._write_failed_marker(
                user_id=user_id,
                period_start=period_start,
                period_end=period_end,
            )
        except Exception:
            # A database that cannot record the marker is retried as a whole.
            self._logger.warning(
                "digest failure could not be recorded",
                extra={"userId": user_id},
            )

    async def _collect_items(
        self, *, user_id: str, period_start: datetime, period_end: datetime
    ) -> list[DigestItemDraft]:
        """Read the period's activity and return the ordered item drafts."""
        async with self._database.session_scope() as session:
            drafts: list[DigestItemDraft] = []

            approvals = (
                (
                    await session.execute(
                        select(_APPROVALS).where(
                            _APPROVALS.c.owner_user_id == user_id,
                            _APPROVALS.c.status == "pending",
                            _APPROVALS.c.created_at <= period_end,
                        )
                    )
                )
                .mappings()
                .all()
            )
            for approval in approvals:
                drafts.append(
                    DigestItemDraft(
                        category=DigestItemCategory.PENDING_APPROVAL,
                        target_type=DigestTargetType.ACTION,
                        target_id=str(approval["action_id"]),
                        occurred_at=_as_utc(approval["created_at"]),
                    )
                )

            # A resolved thread belongs to the period its close falls in and
            # shows that time, so a thread that went quiet before it closed is
            # not misfiled (FEAT-012, FEAT-004, C-001 revision 19). A thread
            # closed before the close time existed falls back to its last
            # message, the only time the old row carries.
            resolved_at = func.coalesce(_THREADS.c.closed_at, _THREADS.c.last_message_at)
            resolved_threads = (
                (
                    await session.execute(
                        select(_THREADS)
                        .join(
                            _THREAD_PARTICIPANTS,
                            _THREAD_PARTICIPANTS.c.thread_id == _THREADS.c.id,
                        )
                        .where(
                            _THREAD_PARTICIPANTS.c.user_id == user_id,
                            _THREAD_PARTICIPANTS.c.role.in_(("owner", "recipient")),
                            _THREADS.c.status == "closed",
                            resolved_at > period_start,
                            resolved_at <= period_end,
                        )
                    )
                )
                .mappings()
                .all()
            )
            for thread in resolved_threads:
                drafts.append(
                    DigestItemDraft(
                        category=DigestItemCategory.RESOLVED_THREAD,
                        target_type=DigestTargetType.THREAD,
                        target_id=str(thread["id"]),
                        occurred_at=_as_utc(
                            thread["closed_at"] or thread["last_message_at"]
                        ),
                    )
                )

            executed_actions = (
                (
                    await session.execute(
                        select(_ACTIONS).where(
                            _ACTIONS.c.owner_user_id == user_id,
                            _ACTIONS.c.status == "executed",
                            _ACTIONS.c.executed_at.is_not(None),
                            _ACTIONS.c.executed_at > period_start,
                            _ACTIONS.c.executed_at <= period_end,
                        )
                    )
                )
                .mappings()
                .all()
            )
            for action in executed_actions:
                drafts.append(
                    DigestItemDraft(
                        category=DigestItemCategory.EXECUTED_ACTION,
                        target_type=DigestTargetType.ACTION,
                        target_id=str(action["id"]),
                        occurred_at=_as_utc(action["executed_at"]),
                    )
                )

            failed_actions = (
                (
                    await session.execute(
                        select(_ACTIONS).where(
                            _ACTIONS.c.owner_user_id == user_id,
                            _ACTIONS.c.status == "failed",
                            _ACTIONS.c.created_at <= period_end,
                        )
                    )
                )
                .mappings()
                .all()
            )
            for action in failed_actions:
                occurred_at = _as_utc(action["executed_at"] or action["created_at"])
                if not period_start < occurred_at <= period_end:
                    continue
                drafts.append(
                    DigestItemDraft(
                        category=DigestItemCategory.UNFINISHED,
                        target_type=DigestTargetType.ACTION,
                        target_id=str(action["id"]),
                        occurred_at=occurred_at,
                    )
                )

            paused_threads = (
                (
                    await session.execute(
                        select(_THREADS)
                        .join(
                            _THREAD_PARTICIPANTS,
                            _THREAD_PARTICIPANTS.c.thread_id == _THREADS.c.id,
                        )
                        .where(
                            _THREAD_PARTICIPANTS.c.user_id == user_id,
                            _THREAD_PARTICIPANTS.c.role.in_(("owner", "recipient")),
                            _THREADS.c.status == "paused",
                        )
                    )
                )
                .mappings()
                .all()
            )
            for thread in paused_threads:
                if not thread["pause_causes"]:
                    continue
                occurred_at = _as_utc(thread["paused_at"] or thread["last_message_at"])
                if not period_start < occurred_at <= period_end:
                    continue
                drafts.append(
                    DigestItemDraft(
                        category=DigestItemCategory.UNFINISHED,
                        target_type=DigestTargetType.THREAD,
                        target_id=str(thread["id"]),
                        occurred_at=occurred_at,
                    )
                )

        return order_digest_items(_dedupe(drafts))

    async def _owner_context(self, user_id: str) -> _OwnerContext | None:
        async with self._database.session_scope() as session:
            row = (
                (
                    await session.execute(
                        select(
                            _USERS.c.time_zone,
                            _NOTIFICATION_PREFERENCES.c.channels,
                            _NOTIFICATION_PREFERENCES.c.quiet_start,
                            _NOTIFICATION_PREFERENCES.c.quiet_end,
                        )
                        .join(
                            _NOTIFICATION_PREFERENCES,
                            _NOTIFICATION_PREFERENCES.c.user_id == _USERS.c.id,
                        )
                        .where(_USERS.c.id == user_id)
                    )
                )
                .mappings()
                .first()
            )
        if row is None:
            return None
        return _OwnerContext(
            time_zone=str(row["time_zone"]),
            channels=str(row["channels"]),
            quiet_start=row["quiet_start"],
            quiet_end=row["quiet_end"],
        )

    def _quiet_window_at(
        self, context: _OwnerContext | None, instant: datetime
    ) -> tuple[datetime, datetime] | None:
        if context is None:
            return None
        return quiet_window(
            quiet_start=context.quiet_start,
            quiet_end=context.quiet_end,
            time_zone=context.time_zone,
            now=instant,
        )

    async def _finalize(
        self,
        *,
        digest_id: str,
        user_id: str,
        drafts: Sequence[DigestItemDraft],
        state: DigestState,
        delivered_at: datetime | None,
    ) -> None:
        """Write every item and the delivery state in one transaction.

        The marker and the items are separate commits, so a failure here leaves
        the failed marker and no item rows (FEAT-012).
        """
        async with self._database.session_scope() as session:
            await self._clear_items_in(session, digest_id)
            for draft in drafts:
                await session.execute(
                    insert(_DIGEST_ITEMS).values(
                        id=str(uuid4()),
                        digest_id=digest_id,
                        category=draft.category.value,
                        target_type=draft.target_type.value,
                        target_id=draft.target_id,
                        occurred_at=draft.occurred_at,
                    )
                )
            await session.execute(
                update(_DIGESTS)
                .where(_DIGESTS.c.id == digest_id, _DIGESTS.c.user_id == user_id)
                .values(
                    generated_at=self._clock(),
                    state=state.value,
                    delivered_at=delivered_at,
                )
            )

    async def _clear_items(self, digest_id: str) -> None:
        async with self._database.session_scope() as session:
            await self._clear_items_in(session, digest_id)

    async def _clear_items_in(self, session: AsyncSession, digest_id: str) -> None:
        await session.execute(delete(_DIGEST_ITEMS).where(_DIGEST_ITEMS.c.digest_id == digest_id))

    async def _remove_digest(self, digest_id: str, user_id: str) -> None:
        async with self._database.session_scope() as session:
            await self._clear_items_in(session, digest_id)
            await session.execute(
                delete(_DIGESTS).where(_DIGESTS.c.id == digest_id, _DIGESTS.c.user_id == user_id)
            )

    # -- Hold and release -------------------------------------------------

    async def _schedule_release(
        self,
        *,
        digest_id: str,
        user_id: str,
        period_end: datetime,
        window: tuple[datetime, datetime] | None,
    ) -> None:
        now = self._clock()
        if window is not None and now < window[1]:
            job_id = f"digest-release:{digest_id}"
            envelope = Envelope(
                job_id=job_id,
                topic=DIGEST_RELEASE_TOPIC,
                attempt=1,
                correlation_id=job_id,
                occurred_at=now,
                payload={"digestId": digest_id, "userId": user_id},
            )
            try:
                await self._scheduler.enqueue(
                    DIGEST_RELEASE_TOPIC,
                    envelope,
                    delay_seconds=(window[1] - now).total_seconds(),
                )
            except Exception as exc:
                raise RetryableJobError("the held digest release was not scheduled") from exc
            return
        await self._release(digest_id=digest_id, user_id=user_id)

    async def _release_if_due(self, *, digest_id: str, user_id: str, period_end: datetime) -> None:
        context = await self._owner_context(user_id)
        window = self._quiet_window_at(context, period_end)
        await self._schedule_release(
            digest_id=digest_id,
            user_id=user_id,
            period_end=period_end,
            window=window,
        )

    async def handle_release(self, envelope: Envelope) -> None:
        """Move a held digest to delivered once its quiet window has ended."""
        payload = _validate(DigestReleasePayload, envelope.payload)
        effect_key = f"digests:release:{payload.digest_id}"
        claim = await self._guard.claim(effect_key)
        if claim.duplicate:
            return
        try:
            await self._release(digest_id=payload.digest_id, user_id=payload.user_id)
        except Exception as exc:
            await self._guard.release(effect_key)
            raise RetryableJobError("the held digest was not released") from exc
        await self._guard.complete(effect_key, "delivered")

    async def _release(self, *, digest_id: str, user_id: str) -> None:
        context = await self._owner_context(user_id)
        delivered_at = None if context is None or context.channels == "none" else self._clock()
        async with self._database.session_scope() as session:
            await session.execute(
                update(_DIGESTS)
                .where(
                    _DIGESTS.c.id == digest_id,
                    _DIGESTS.c.user_id == user_id,
                    _DIGESTS.c.state == DigestState.HELD.value,
                )
                .values(
                    state=DigestState.DELIVERED.value,
                    delivered_at=delivered_at,
                )
            )
        if context is None or context.channels != "none":
            await self._enqueue_delivery(digest_id=digest_id, user_id=user_id)

    async def _enqueue_delivery(self, *, digest_id: str, user_id: str) -> None:
        """Publish one notification delivery for a digest that reached delivered.

        The digest is already readable in the app; the delivery job carries only
        identifiers, and the notification handler applies the owner's channels
        and quiet hours and sends the /digest link (FEAT-012, Screen 27).
        """
        now = _as_utc(self._clock())
        job_id = f"digest-delivery:{digest_id}"
        envelope = Envelope(
            job_id=job_id,
            topic=NOTIFICATION_DELIVERY_TOPIC,
            attempt=1,
            correlation_id=job_id,
            occurred_at=now,
            payload={
                "notificationId": f"digest:{digest_id}",
                "kind": NotificationKind.DIGEST.value,
                "userId": user_id,
                "digestId": digest_id,
                "data": {"digestId": digest_id, "route": "/digest"},
            },
        )
        try:
            await self._scheduler.enqueue(NOTIFICATION_DELIVERY_TOPIC, envelope)
        except Exception as exc:
            # The digest is committed; retry the job so delivery is not silently
            # lost. The replay re-publishes under the same effect key.
            raise RetryableJobError("the digest delivery was not queued") from exc

    # -- Retention --------------------------------------------------------

    async def prune_expired(self, now: datetime | None = None) -> int:
        """Delete digest history older than the retention window (NFR-042)."""
        instant = _as_utc(now or self._clock())
        cutoff = instant - timedelta(days=self._settings.retention_days)
        async with self._database.session_scope() as session:
            expired = (
                (await session.execute(select(_DIGESTS.c.id).where(_DIGESTS.c.period_end < cutoff)))
                .scalars()
                .all()
            )
            if not expired:
                return 0
            identifiers = list(expired)
            await session.execute(
                delete(_DIGEST_ITEMS).where(_DIGEST_ITEMS.c.digest_id.in_(identifiers))
            )
            await session.execute(delete(_DIGESTS).where(_DIGESTS.c.id.in_(identifiers)))
        self._logger.info("digest history pruned", extra={"removed": len(identifiers)})
        return len(identifiers)


__all__ = [
    "DIGEST_BUILD_TOPIC",
    "DIGEST_METADATA",
    "DIGEST_REBUILD_TOPIC",
    "DIGEST_RELEASE_TOPIC",
    "DIGEST_SCHEDULE_TOPIC",
    "DigestBuildPayload",
    "DigestItemCategory",
    "DigestItemDraft",
    "DigestJobSettings",
    "DigestJobs",
    "DigestRebuildPayload",
    "DigestReleasePayload",
    "DigestSchedulePayload",
    "DigestState",
    "DigestTargetType",
    "enqueue_digest_tick",
    "order_digest_items",
]
