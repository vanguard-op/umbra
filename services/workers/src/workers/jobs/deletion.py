"""Account purge worker: a deleted account is removed when its window ends.

The handler is the asynchronous half of FEAT-015 and NFR-031. An owner's deletion
request marks the account deleted and records `User.deletionScheduledFor`: the
request time plus the 30-day window (FEAT-015, Screen 24). This worker runs on a
schedule, finds every account whose window has closed, and removes it from each
store the data lifecycle names: the profile and its photo object, the shadow and
its memories, the account's messages, actions and approvals, connections,
invites, blocks, friendships, passkeys, and refresh sessions. The account row is
deleted last, so the email stays unusable until removal has actually completed;
deleting the row frees it for a fresh account with no history (FEAT-001,
NFR-031).

Reports outlive their reporter: the reporter link is cleared while the
pseudonymous reference stays, and the safety case remains under its own
retention (FEAT-010, NFR-036). Audit rows are append-only and are not touched
here; they follow their own retention (NFR-034).

The sweep is bounded per tick and each account is a separate job, so one
account's failure never holds up the rest. The object-store and session-cache
effects are idempotent and run before the database transaction, and the account
row is deleted only after every other store is clear. A retry resumes the same
work; a completed purge is a no-op. Log lines carry counts and identifiers
only, never an email, a display name, or a photo.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from pydantic.alias_generators import to_camel
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    MetaData,
    String,
    Table,
    delete,
    func,
    or_,
    select,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession

from workers.db import Database
from workers.envelope import Envelope
from workers.idempotency import EffectKeyGuard
from workers.jobs.notifications import JobScheduler
from workers.retry import RetryableJobError, TerminalJobError

DELETION_SCHEDULE_TOPIC = "deletion.schedule"
DELETION_PURGE_TOPIC = "deletion.purge"

_LOGGER = logging.getLogger("workers.deletion")


# -- Inbound payloads ---------------------------------------------------------


class _CamelModel(BaseModel):
    """A worker payload whose JSON names are the camelCase the API publishes."""

    model_config = ConfigDict(extra="forbid", alias_generator=to_camel, populate_by_name=True)


class DeletionSchedulePayload(_CamelModel):
    """One scheduling tick; the worker seeds the first and queues each successor."""

    tick_at: datetime | None = None


class DeletionPurgePayload(_CamelModel):
    """One account whose deletion window has ended."""

    user_id: str = Field(min_length=1, max_length=36)


# -- External stores ----------------------------------------------------------


class PhotoStore(Protocol):
    """The object-store boundary that holds an account's profile photo."""

    async def delete(self, key: str) -> None: ...


class RefreshSessions(Protocol):
    """The session-cache boundary that holds an account's refresh credentials."""

    async def revoke_all_for_user(self, user_id: str) -> None: ...


class RedisRefreshSessions:
    """Revoke the refresh credentials the identity service stored in Redis.

    The key layout belongs to the API's identity token store; the purge reads
    the per-account index of token digests, deletes each credential and its
    session lookup, then removes the index (NFR-019, NFR-031). Repeating the
    revocation is harmless because every delete is idempotent.
    """

    _USER_PREFIX = "auth:refresh-user:"
    _REFRESH_PREFIX = "auth:refresh:"
    _SESSION_PREFIX = "auth:refresh-session:"

    def __init__(self, redis: Any) -> None:
        self._redis = redis

    async def revoke_all_for_user(self, user_id: str) -> None:
        user_key = f"{self._USER_PREFIX}{user_id}"
        raw = await self._redis.get(user_key)
        digests = self._decode_list(raw)
        for token_digest in digests:
            token_key = f"{self._REFRESH_PREFIX}{token_digest}"
            record_raw = await self._redis.get(token_key)
            session_id = self._session_id(record_raw)
            await self._redis.delete(token_key)
            if session_id is not None:
                await self._redis.delete(f"{self._SESSION_PREFIX}{session_id}")
        await self._redis.delete(user_key)

    @staticmethod
    def _decode_list(raw: str | None) -> list[str]:
        if raw is None:
            return []
        try:
            payload = json.loads(raw)
        except TypeError, ValueError:
            return []
        return [str(item) for item in payload] if isinstance(payload, list) else []

    @staticmethod
    def _session_id(raw: str | None) -> str | None:
        if raw is None:
            return None
        try:
            payload = json.loads(raw)
            return str(payload["sessionId"])
        except KeyError, TypeError, ValueError:
            return None


# -- Tables the purge reads and writes ----------------------------------------
#
# Workers run no DDL. These declarations mirror the entity definitions in
# docs/Umbra/schema.md and the on-delete rules the Alembic migrations own, so the
# test harness can build the same shape offline. The API's migrations remain the
# authority for production.

DELETION_METADATA = MetaData()

_USERS = Table(
    "users",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("display_name", String(80), nullable=False),
    Column("email", String(320), nullable=False, unique=True),
    Column("photo_url", String(1024), nullable=True),
    Column("locale", String(16), nullable=False),
    Column("time_zone", String(64), nullable=False),
    Column("role", String(24), nullable=False),
    Column("age_attested_at", DateTime(timezone=True), nullable=True),
    Column("status", String(16), nullable=False),
    Column("deletion_scheduled_for", DateTime(timezone=True), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

_PASSKEY_CREDENTIALS = Table(
    "passkey_credentials",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
)

_SHADOWS = Table(
    "shadows",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "user_id",
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    ),
)

_SHADOW_MEMORIES = Table(
    "shadow_memories",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "shadow_id",
        String(36),
        ForeignKey("shadows.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("source_thread_id", String(36), nullable=True),
    Column("source_message_id", String(36), nullable=True),
)

_THREADS = Table(
    "threads",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("status", String(16), nullable=False),
    Column("paused_by_user_id", String(36), nullable=True),
)

_THREAD_PARTICIPANTS = Table(
    "thread_participants",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "thread_id",
        String(36),
        ForeignKey("threads.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("role", String(16), nullable=False),
)

_MESSAGES = Table(
    "messages",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "thread_id",
        String(36),
        ForeignKey("threads.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("sender_type", String(16), nullable=False),
    Column(
        "sender_user_id",
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    ),
    Column(
        "sender_shadow_id",
        String(36),
        ForeignKey("shadows.id", ondelete="SET NULL"),
        nullable=True,
    ),
)

_MESSAGE_HOLDS = Table(
    "message_holds",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "message_id",
        String(36),
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    ),
    Column(
        "reviewed_by_user_id",
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    ),
)

_ACTIONS = Table(
    "actions",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "thread_id",
        String(36),
        ForeignKey("threads.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column(
        "actor_shadow_id",
        String(36),
        ForeignKey("shadows.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column(
        "owner_user_id",
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("idempotency_key", String(255), nullable=False, unique=True),
)

_APPROVALS = Table(
    "approvals",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "action_id",
        String(36),
        ForeignKey("actions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    ),
    Column(
        "owner_user_id",
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    ),
)

_CONNECTIONS = Table(
    "connections",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
)

_REPORTS = Table(
    "reports",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "reporter_user_id",
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    ),
    Column("reporter_ref", String(36), nullable=True),
    Column("thread_id", String(36), nullable=True),
    Column("message_id", String(36), nullable=True),
    Column("category", String(32), nullable=False),
    Column("detail", String(2000), nullable=False),
    Column("status", String(16), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

_AUDIT_EVENTS = Table(
    "audit_events",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("actor_id", String(36), nullable=False),
    Column("actor_role", String(24), nullable=False),
    Column("action", String(120), nullable=False),
    Column("target_type", String(16), nullable=False),
    Column("target_id", String(36), nullable=False),
    Column("reason", String(500), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

_FRIENDSHIPS = Table(
    "friendships",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "requester_id",
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column(
        "addressee_id",
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("status", String(16), nullable=False),
)

_FRIENDSHIP_VOICES = Table(
    "friendship_voices",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column(
        "friendship_id",
        String(36),
        ForeignKey("friendships.id", ondelete="CASCADE"),
        nullable=False,
    ),
)

_INVITES = Table(
    "invites",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("owner_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("invited_email", String(320), nullable=True),
    Column("token_hash", String(128), nullable=False),
)

_FRIEND_GROUPS = Table(
    "friend_groups",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("owner_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
)

_FRIEND_GROUP_MEMBERS = Table(
    "friend_group_members",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "group_id",
        String(36),
        ForeignKey("friend_groups.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
)

_BLOCKS = Table(
    "blocks",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column(
        "blocked_user_id",
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    ),
)

_POLICY_RULES = Table(
    "policy_rules",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
)

_NOTIFICATION_PREFERENCES = Table(
    "notification_preferences",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
)

_DIGESTS = Table(
    "digests",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
)

_DIGEST_ITEMS = Table(
    "digest_items",
    DELETION_METADATA,
    Column("id", String(36), primary_key=True),
    Column(
        "digest_id",
        String(36),
        ForeignKey("digests.id", ondelete="CASCADE"),
        nullable=False,
    ),
)


class PurgeOutcome(StrEnum):
    """What one purge attempt found for its account."""

    PURGED = "purged"
    ABSENT = "absent"
    NOT_DUE = "not_due"


# -- Settings -----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DeletionJobSettings:
    """The sweep bound and cadence (NFR-031)."""

    account_batch_size: int = 100
    schedule_interval_seconds: int = 3600


# -- Helpers ------------------------------------------------------------------


def _as_utc(value: datetime) -> datetime:
    """Return a declared UTC instant even when the driver drops its offset."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _validate[PayloadT: BaseModel](model: type[PayloadT], payload: Mapping[str, Any]) -> PayloadT:
    try:
        return model.model_validate(dict(payload))
    except ValidationError as exc:
        raise TerminalJobError("the job payload does not match the declared shape") from exc


def _tick_envelope(tick: datetime) -> Envelope:
    """Build the deterministic hourly tick envelope for ``tick``."""
    instant = _as_utc(tick).replace(minute=0, second=0, microsecond=0)
    job_id = f"deletion-schedule:{instant.isoformat()}"
    return Envelope(
        job_id=job_id,
        topic=DELETION_SCHEDULE_TOPIC,
        attempt=1,
        correlation_id=job_id,
        occurred_at=instant,
        payload={"tickAt": instant.isoformat()},
    )


async def enqueue_deletion_tick(scheduler: JobScheduler, *, now: datetime | None = None) -> None:
    """Seed the hourly deletion sweep when the worker boots.

    A queue outage is logged rather than failing the whole worker boot: the
    other topics keep running and the next boot seeds the tick again.
    """
    instant = _as_utc(now or datetime.now(UTC))
    try:
        await scheduler.enqueue(DELETION_SCHEDULE_TOPIC, _tick_envelope(instant))
    except Exception:
        _LOGGER.warning("deletion schedule tick was not seeded")


# -- Job ----------------------------------------------------------------------


class DeletionJobs:
    """Sweep due accounts and purge one account at a time."""

    def __init__(
        self,
        *,
        settings: DeletionJobSettings,
        database: Database,
        guard: EffectKeyGuard,
        scheduler: JobScheduler,
        photos: PhotoStore | None = None,
        sessions: RefreshSessions | None = None,
        clock: Callable[[], datetime] | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings
        self._database = database
        self._guard = guard
        self._scheduler = scheduler
        self._photos = photos
        self._sessions = sessions
        self._clock = clock or (lambda: datetime.now(UTC))
        self._logger = logger or _LOGGER

    def handlers(self) -> Mapping[str, Callable[[Envelope], Any]]:
        """The topic-to-handler mapping the process wires into its registry."""
        return {
            DELETION_SCHEDULE_TOPIC: self.handle_schedule,
            DELETION_PURGE_TOPIC: self.handle_purge,
        }

    # -- Schedule ---------------------------------------------------------

    async def handle_schedule(self, envelope: Envelope) -> None:
        """Queue one purge job for each due account, up to the run bound."""
        _validate(DeletionSchedulePayload, envelope.payload)
        now = self._clock()
        async with self._database.session_scope() as session:
            rows = (
                (
                    await session.execute(
                        select(
                            _USERS.c.id,
                            _USERS.c.deletion_scheduled_for,
                        )
                        .where(_USERS.c.deletion_scheduled_for.is_not(None))
                        .where(_USERS.c.deletion_scheduled_for <= now)
                        .order_by(
                            _USERS.c.deletion_scheduled_for,
                            _USERS.c.id,
                        )
                        .limit(self._settings.account_batch_size)
                    )
                )
                .mappings()
                .all()
            )

        queued = 0
        for row in rows:
            due_at = _as_utc(row["deletion_scheduled_for"])
            await self._enqueue_purge(user_id=str(row["id"]), due_at=due_at)
            queued += 1

        self._logger.info(
            "deletion schedule tick",
            extra={"jobId": envelope.job_id, "accountsQueued": queued},
        )
        await self._schedule_next_tick(now)

    async def _enqueue_purge(self, *, user_id: str, due_at: datetime) -> None:
        job_id = f"deletion-purge:{user_id}"
        envelope = Envelope(
            job_id=job_id,
            topic=DELETION_PURGE_TOPIC,
            attempt=1,
            correlation_id=job_id,
            occurred_at=due_at,
            payload={"userId": user_id},
        )
        try:
            await self._scheduler.enqueue(DELETION_PURGE_TOPIC, envelope)
        except Exception as exc:
            raise RetryableJobError("the account purge was not queued") from exc

    async def _schedule_next_tick(self, now: datetime) -> None:
        interval = timedelta(seconds=self._settings.schedule_interval_seconds)
        next_tick = now + interval
        envelope = _tick_envelope(next_tick)
        try:
            await self._scheduler.enqueue(
                DELETION_SCHEDULE_TOPIC,
                envelope,
                delay_seconds=max(0.0, (next_tick - now).total_seconds()),
            )
        except Exception as exc:
            raise RetryableJobError("the next deletion schedule tick was not queued") from exc

    # -- Purge ------------------------------------------------------------

    async def handle_purge(self, envelope: Envelope) -> None:
        """Remove one account and every store the data lifecycle names."""
        payload = _validate(DeletionPurgePayload, envelope.payload)
        user_id = payload.user_id
        effect_key = f"deletion:purge:{user_id}"
        claim = await self._guard.claim(effect_key)
        if claim.duplicate:
            self._logger.info(
                "duplicate account purge acknowledged",
                extra={"jobId": envelope.job_id, "userId": user_id, "result": claim.result},
            )
            return

        try:
            outcome = await self._purge(user_id)
        except RetryableJobError, TerminalJobError:
            await self._guard.release(effect_key)
            raise
        except Exception as exc:
            await self._guard.release(effect_key)
            raise RetryableJobError("the account purge did not complete") from exc

        if outcome is PurgeOutcome.NOT_DUE:
            # A stale or early job must not consume the effect key: the account
            # still needs its purge when the window actually closes.
            await self._guard.release(effect_key)
            return

        await self._guard.complete(effect_key, outcome.value)
        self._logger.info(
            "account purge completed",
            extra={
                "jobId": envelope.job_id,
                "userId": user_id,
                "accountsPurged": 1 if outcome is PurgeOutcome.PURGED else 0,
            },
        )

    async def _purge(self, user_id: str) -> PurgeOutcome:
        """Purge one account; return whether a row was removed.

        External stores are cleared first because they are idempotent and a
        retry can re-drive them. The database work is one transaction and the
        account row goes last, so the email is freed only when every other
        store is clear.
        """
        async with self._database.session_scope() as session:
            user = await self._load_account(session, user_id)
            if user is None:
                return PurgeOutcome.ABSENT
            if not await self._due(user):
                self._logger.info(
                    "account purge not yet due",
                    extra={"userId": user_id},
                )
                return PurgeOutcome.NOT_DUE
            photo_url = user["photo_url"]

        if photo_url is not None:
            if self._photos is None:
                raise RetryableJobError("the profile photo store is not configured")
            try:
                await self._photos.delete(str(photo_url))
            except Exception as exc:
                raise RetryableJobError("the profile photo was not removed") from exc

        if self._sessions is not None:
            try:
                await self._sessions.revoke_all_for_user(user_id)
            except Exception as exc:
                raise RetryableJobError("the refresh sessions were not revoked") from exc

        async with self._database.session_scope() as session:
            # Re-read under the write transaction: another sweep may have
            # completed the purge while the external stores were being cleared.
            user = await self._load_account(session, user_id)
            if user is None:
                return PurgeOutcome.ABSENT
            await self._remove_rows(session, user_id=user_id, email=str(user["email"]))
        return PurgeOutcome.PURGED

    async def _load_account(self, session: AsyncSession, user_id: str) -> Mapping[str, Any] | None:
        user = (
            (
                await session.execute(
                    select(
                        _USERS.c.id,
                        _USERS.c.email,
                        _USERS.c.photo_url,
                        _USERS.c.deletion_scheduled_for,
                    ).where(_USERS.c.id == user_id)
                )
            )
            .mappings()
            .first()
        )
        return user

    async def _due(self, user: Mapping[str, Any]) -> bool:
        scheduled_for = user["deletion_scheduled_for"]
        if scheduled_for is None:
            return False
        return _as_utc(scheduled_for) <= _as_utc(self._clock())

    async def _remove_rows(self, session: AsyncSession, *, user_id: str, email: str) -> None:
        """Delete the account's rows in dependency order, the account row last."""
        shadow_id = await session.scalar(select(_SHADOWS.c.id).where(_SHADOWS.c.user_id == user_id))

        # NFR-036: the safety case outlives its reporter with no account link.
        await session.execute(
            update(_REPORTS)
            .where(_REPORTS.c.reporter_user_id == user_id)
            .values(reporter_user_id=None)
        )

        # A human or shadow message carries a sender that must not vanish while
        # the row stays: the account's own messages go with it (FEAT-001).
        message_filter = [_MESSAGES.c.sender_user_id == user_id]
        if shadow_id is not None:
            message_filter.append(_MESSAGES.c.sender_shadow_id == shadow_id)
        await session.execute(delete(_MESSAGES).where(or_(*message_filter)))

        # An invite addressed to the address is the deleted person's personal
        # data too, and a fresh account must not inherit it (FEAT-001).
        await session.execute(
            delete(_INVITES).where(
                or_(
                    _INVITES.c.owner_id == user_id,
                    func.lower(_INVITES.c.invited_email) == email.lower(),
                )
            )
        )

        # The remaining rows cascade from the account, its shadow, or the rows
        # already removed: passkeys, memories, friendships and their voices,
        # blocks, groups and memberships, policy rules, connections, actions and
        # approvals, preferences, digests, and thread participation.
        await session.execute(delete(_USERS).where(_USERS.c.id == user_id))


__all__ = [
    "DELETION_METADATA",
    "DELETION_PURGE_TOPIC",
    "DELETION_SCHEDULE_TOPIC",
    "DeletionJobSettings",
    "DeletionJobs",
    "DeletionPurgePayload",
    "DeletionSchedulePayload",
    "PhotoStore",
    "PurgeOutcome",
    "RedisRefreshSessions",
    "RefreshSessions",
    "enqueue_deletion_tick",
]
