"""Test harness for the worker jobs.

Every test runs offline: Redis is an in-memory double, the database is a SQLite
file built from the safety tables, and the model gateway is a programmable
classifier. No socket is opened and no test sleeps.
"""

from __future__ import annotations

import sys
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

import pytest  # noqa: E402
from sqlalchemy import event, insert  # noqa: E402

from workers.config import Settings  # noqa: E402
from workers.consumer import Consumer, RedisQueue  # noqa: E402
from workers.db import Database  # noqa: E402
from workers.dispatch import HandlerRegistry  # noqa: E402
from workers.envelope import Envelope  # noqa: E402
from workers.idempotency import EffectKeyGuard  # noqa: E402
from workers.jobs.analytics import (  # noqa: E402
    ANALYTICS_INGEST_TOPIC,
    AnalyticsJobs,
    AnalyticsJobSettings,
)
from workers.jobs.deletion import (  # noqa: E402
    DELETION_METADATA,
    DeletionJobs,
    DeletionJobSettings,
    RedisRefreshSessions,
)
from workers.jobs.digests import (  # noqa: E402
    DIGEST_METADATA,
    DigestJobs,
    DigestJobSettings,
)
from workers.jobs.notifications import (  # noqa: E402
    NOTIFICATION_METADATA,
    DeliveryReceipt,
    EmailMessage,
    NotificationJobs,
    NotificationJobSettings,
    PushMessage,
)
from workers.jobs.safety import (  # noqa: E402
    SAFETY_CHECK_TOPIC,
    SAFETY_METADATA,
    SAFETY_RELEASE_TOPIC,
    Classification,
    RiskCategory,
    SafetyJobs,
)

USERS = SAFETY_METADATA.tables["users"]
THREADS = SAFETY_METADATA.tables["threads"]
THREAD_PARTICIPANTS = SAFETY_METADATA.tables["thread_participants"]
MESSAGES = SAFETY_METADATA.tables["messages"]
MESSAGE_HOLDS = SAFETY_METADATA.tables["message_holds"]
REPORTS = SAFETY_METADATA.tables["reports"]

NOW = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)


class FakeRedis:
    """In-memory Redis double for effect keys and sorted-set queues."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.sorted: dict[str, dict[str, float]] = {}

    async def set(
        self, key: str, value: str, *, ex: int | None = None, nx: bool = False
    ) -> bool | None:
        if nx and key in self.values:
            return None
        self.values[key] = value
        return True

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def delete(self, *keys: str) -> int:
        removed = 0
        for key in keys:
            if key in self.values:
                del self.values[key]
                removed += 1
        return removed

    async def zadd(self, key: str, mapping: dict[str, float]) -> int:
        bucket = self.sorted.setdefault(key, {})
        added = 0
        for member, score in mapping.items():
            if member not in bucket:
                added += 1
            bucket[member] = float(score)
        return added

    async def zrangebyscore(
        self,
        key: str,
        minimum: float | str,
        maximum: float | str,
        *,
        start: int | None = None,
        num: int | None = None,
    ) -> list[str]:
        low = float("-inf") if minimum in ("-inf", float("-inf")) else float(minimum)
        high = float("inf") if maximum in ("+inf", "inf", float("inf")) else float(maximum)
        members = sorted(
            (score, member)
            for member, score in self.sorted.get(key, {}).items()
            if low <= score <= high
        )
        ordered = [member for _score, member in members]
        if start is not None:
            ordered = ordered[start:]
        if num is not None:
            ordered = ordered[:num]
        return ordered

    async def zrem(self, key: str, *members: str) -> int:
        bucket = self.sorted.get(key, {})
        removed = 0
        for member in members:
            if member in bucket:
                del bucket[member]
                removed += 1
        return removed

    async def zcard(self, key: str) -> int:
        return len(self.sorted.get(key, {}))

    async def aclose(self) -> None:
        return None


class FakeClassifier:
    """Programmable C-004 classifier double."""

    def __init__(self) -> None:
        self.label = RiskCategory.NONE
        self.score = 0.0
        self.error: Exception | None = None
        self.calls = 0
        self.last: tuple[str, object, object] | None = None

    async def classify(
        self, *, body: str, sender_type: object, direction: object
    ) -> Classification:
        self.calls += 1
        self.last = (body, sender_type, direction)
        if self.error is not None:
            raise self.error
        return Classification(label=self.label, score=self.score)


@dataclass(frozen=True, slots=True)
class SeedIds:
    user_id: str
    thread_id: str
    message_id: str


@dataclass(frozen=True, slots=True)
class HoldIds:
    user_id: str
    thread_id: str
    message_id: str
    hold_id: str


class Seeder:
    """Insert the rows the safety job reads and writes."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._counter = 0

    def _identifier(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}-{self._counter}"

    async def message(
        self,
        *,
        locale: str = "en-US",
        sender_type: str = "shadow",
        status: str = "sent",
        body: str = "A private message.",
        thread_status: str = "active",
        pause_causes: list[str] | None = None,
        paused_by_user_id: str | None = None,
        paused_at: datetime | None = None,
    ) -> SeedIds:
        user_id = self._identifier("user")
        thread_id = self._identifier("thread")
        message_id = self._identifier("message")
        owner_cause = pause_causes is not None and "owner" in pause_causes
        async with self._database.session_scope() as session:
            await session.execute(insert(USERS).values(id=user_id, locale=locale))
            await session.execute(
                insert(THREADS).values(
                    id=thread_id,
                    status=thread_status,
                    pause_causes=[] if pause_causes is None else pause_causes,
                    # An owner cause names the thread's seeded owner by default.
                    paused_by_user_id=(
                        paused_by_user_id
                        if paused_by_user_id is not None
                        else (user_id if owner_cause else None)
                    ),
                    paused_at=paused_at,
                )
            )
            await session.execute(
                insert(THREAD_PARTICIPANTS).values(
                    id=self._identifier("participant"),
                    thread_id=thread_id,
                    user_id=user_id,
                    role="owner",
                )
            )
            await session.execute(
                insert(MESSAGES).values(
                    id=message_id,
                    thread_id=thread_id,
                    sender_type=sender_type,
                    sender_user_id=None,
                    sender_shadow_id=None,
                    body=body,
                    status=status,
                )
            )
        return SeedIds(user_id=user_id, thread_id=thread_id, message_id=message_id)

    async def held(
        self,
        *,
        status: str = "held",
        category: str = "self_harm",
        locale: str = "en-US",
        pause_causes: list[str] | None = None,
        paused_by_user_id: str | None = None,
        paused_at: datetime | None = None,
    ) -> HoldIds:
        seed = await self.message(
            locale=locale,
            status="held",
            thread_status="paused",
            pause_causes=pause_causes,
            paused_by_user_id=paused_by_user_id,
            paused_at=paused_at,
        )
        hold_id = self._identifier("hold")
        reviewer_id = self._identifier("reviewer")
        async with self._database.session_scope() as session:
            await session.execute(insert(USERS).values(id=reviewer_id, locale=locale))
            await session.execute(
                insert(MESSAGE_HOLDS).values(
                    id=hold_id,
                    message_id=seed.message_id,
                    category=category,
                    severity=0.9,
                    reason="We paused this message for a safety review.",
                    status=status,
                    reviewed_by_user_id=reviewer_id,
                    reviewed_at=NOW,
                    created_at=NOW,
                )
            )
            await session.execute(
                insert(REPORTS).values(
                    id=self._identifier("report"),
                    reporter_user_id=None,
                    reporter_ref=None,
                    source="safety_check",
                    hold_id=hold_id,
                    thread_id=seed.thread_id,
                    message_id=seed.message_id,
                    category="self_harm",
                    detail="We paused this message for a safety review.",
                    status="open",
                    created_at=NOW,
                    resolved_at=None,
                )
            )
        return HoldIds(
            user_id=seed.user_id,
            thread_id=seed.thread_id,
            message_id=seed.message_id,
            hold_id=hold_id,
        )


@pytest.fixture
def fake_redis() -> FakeRedis:
    return FakeRedis()


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        environment="test",
        database_url="sqlite+aiosqlite://",
        redis_url="redis://localhost:0/0",
        worker_queues=f"{SAFETY_CHECK_TOPIC},{SAFETY_RELEASE_TOPIC}",
        max_attempts=1,
        backoff_base_seconds=0.0,
        backoff_max_seconds=0.0,
        risk_threshold=0.5,
        model_gateway_url="https://model-gateway.invalid",
        classification_model_version="safety-classifier-test",
    )


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    database = Database(f"sqlite+aiosqlite:///{tmp_path / 'workers.sqlite3'}")

    @event.listens_for(database.engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with database.engine.begin() as connection:
        await connection.run_sync(SAFETY_METADATA.create_all)
    try:
        yield database
    finally:
        await database.dispose()


@pytest.fixture
def seeder(database: Database) -> Seeder:
    return Seeder(database)


@pytest.fixture
def classifier() -> FakeClassifier:
    return FakeClassifier()


@pytest.fixture
def clock() -> Callable[[], datetime]:
    return lambda: NOW


@pytest.fixture
def jobs(
    settings: Settings,
    database: Database,
    fake_redis: FakeRedis,
    classifier: FakeClassifier,
    clock: Callable[[], datetime],
) -> SafetyJobs:
    guard = EffectKeyGuard(fake_redis, ttl_seconds=3600)
    return SafetyJobs(
        settings=settings,
        database=database,
        guard=guard,
        classifier=classifier,
        clock=clock,
    )


@pytest.fixture
def queue_clock() -> list[float]:
    return [1000.0]


def make_envelope(
    topic: str,
    payload: dict[str, object],
    *,
    attempt: int = 1,
    job_id: str = "job-1",
) -> Envelope:
    return Envelope(
        job_id=job_id,
        topic=topic,
        attempt=attempt,
        correlation_id="correlation-1",
        occurred_at=NOW,
        payload=payload,
    )


def make_consumer(
    settings: Settings,
    jobs: SafetyJobs,
    fake_redis: FakeRedis,
    queue_clock: list[float],
) -> tuple[Consumer, RedisQueue]:
    registry = HandlerRegistry(
        {
            SAFETY_CHECK_TOPIC: jobs.handle_check,
            SAFETY_RELEASE_TOPIC: jobs.handle_release,
        }
    )
    queue = RedisQueue(fake_redis, clock=lambda: queue_clock[0])
    return Consumer(settings=settings, registry=registry, queue=queue), queue


# -- Notification harness -----------------------------------------------------

NOTIFICATION_USERS = NOTIFICATION_METADATA.tables["users"]
NOTIFICATION_PREFERENCES = NOTIFICATION_METADATA.tables["notification_preferences"]
NOTIFICATION_DIGESTS = NOTIFICATION_METADATA.tables["digests"]
NOTIFICATION_DIGEST_ITEMS = NOTIFICATION_METADATA.tables["digest_items"]


class MutableClock:
    """A controllable server clock; tests advance it instead of sleeping."""

    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta: float) -> None:
        self.now += timedelta(**delta)


class FakePushClient:
    """Programmable push provider double."""

    def __init__(self, *, error: Exception | None = None) -> None:
        self.error = error
        self.messages: list[PushMessage] = []

    async def send(self, message: PushMessage) -> str | None:
        if self.error is not None:
            raise self.error
        self.messages.append(message)
        return "push-receipt"


class FakeEmailClient:
    """Programmable transactional email double."""

    def __init__(self, *, error: Exception | None = None) -> None:
        self.error = error
        self.messages: list[EmailMessage] = []

    async def send(self, message: EmailMessage) -> str | None:
        if self.error is not None:
            raise self.error
        self.messages.append(message)
        return "email-receipt"


class FakeScheduler:
    """Record quiet-hours deferrals instead of writing to Redis."""

    def __init__(self, *, error: Exception | None = None) -> None:
        self.error = error
        self.scheduled: list[tuple[str, Envelope, float]] = []

    async def enqueue(
        self, topic: str, envelope: Envelope, *, delay_seconds: float = 0.0
    ) -> None:
        if self.error is not None:
            raise self.error
        self.scheduled.append((topic, envelope, delay_seconds))


class NotificationSeeder:
    """Insert the account and preference rows a notification reads."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._counter = 0

    def _identifier(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}-{self._counter}"

    async def user(
        self,
        *,
        email: str = "owner@example.test",
        time_zone: str = "Etc/UTC",
    ) -> str:
        user_id = self._identifier("user")
        async with self._database.session_scope() as session:
            await session.execute(
                insert(NOTIFICATION_USERS).values(
                    id=user_id, email=email, time_zone=time_zone
                )
            )
        return user_id

    async def preference(
        self,
        user_id: str,
        *,
        channels: str = "push",
        quiet_start: str | None = None,
        quiet_end: str | None = None,
        digest_hour: int = 9,
    ) -> str:
        preference_id = self._identifier("preference")
        async with self._database.session_scope() as session:
            await session.execute(
                insert(NOTIFICATION_PREFERENCES).values(
                    id=preference_id,
                    user_id=user_id,
                    digest_hour=digest_hour,
                    channels=channels,
                    quiet_start=quiet_start,
                    quiet_end=quiet_end,
                )
            )
        return preference_id

    async def owner(
        self,
        *,
        email: str = "owner@example.test",
        time_zone: str = "Etc/UTC",
        channels: str = "push",
        quiet_start: str | None = None,
        quiet_end: str | None = None,
    ) -> str:
        user_id = await self.user(email=email, time_zone=time_zone)
        await self.preference(
            user_id,
            channels=channels,
            quiet_start=quiet_start,
            quiet_end=quiet_end,
        )
        return user_id

    async def digest(
        self,
        user_id: str,
        *,
        state: str = "delivered",
        items: int = 1,
        delivered_at: datetime | None = None,
    ) -> str:
        """Persist one digest and its item rows (FEAT-012, Screen 27)."""
        digest_id = self._identifier("digest")
        async with self._database.session_scope() as session:
            await session.execute(
                insert(NOTIFICATION_DIGESTS).values(
                    id=digest_id,
                    user_id=user_id,
                    period_start=NOW - timedelta(days=1),
                    period_end=NOW,
                    generated_at=NOW,
                    state=state,
                    delivered_at=delivered_at,
                )
            )
            for _ in range(items):
                await session.execute(
                    insert(NOTIFICATION_DIGEST_ITEMS).values(
                        id=self._identifier("item"),
                        digest_id=digest_id,
                        category="resolved_thread",
                        target_type="thread",
                        target_id=self._identifier("thread"),
                        occurred_at=NOW,
                    )
                )
        return digest_id


@pytest.fixture
async def notification_database(tmp_path: Path) -> AsyncIterator[Database]:
    database = Database(
        f"sqlite+aiosqlite:///{tmp_path / 'notifications.sqlite3'}"
    )
    async with database.engine.begin() as connection:
        await connection.run_sync(NOTIFICATION_METADATA.create_all)
    try:
        yield database
    finally:
        await database.dispose()


@pytest.fixture
def notification_seeder(notification_database: Database) -> NotificationSeeder:
    return NotificationSeeder(notification_database)


@pytest.fixture
def notification_clock() -> MutableClock:
    return MutableClock(NOW)


@pytest.fixture
def push_client() -> FakePushClient:
    return FakePushClient()


@pytest.fixture
def email_client() -> FakeEmailClient:
    return FakeEmailClient()


@pytest.fixture
def scheduler() -> FakeScheduler:
    return FakeScheduler()


@pytest.fixture
def receipts() -> list[DeliveryReceipt]:
    return []


@pytest.fixture
def notification_jobs(
    notification_database: Database,
    fake_redis: FakeRedis,
    notification_clock: MutableClock,
    push_client: FakePushClient,
    email_client: FakeEmailClient,
    scheduler: FakeScheduler,
    receipts: list[DeliveryReceipt],
) -> NotificationJobs:
    return NotificationJobs(
        settings=NotificationJobSettings(),
        database=notification_database,
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
        scheduler=scheduler,
        push=push_client,
        email=email_client,
        receipt_sink=receipts.append,
        clock=notification_clock,
    )


# -- Digest harness ----------------------------------------------------------

DIGEST_USERS = DIGEST_METADATA.tables["users"]
DIGEST_PREFERENCES = DIGEST_METADATA.tables["notification_preferences"]
DIGEST_THREADS = DIGEST_METADATA.tables["threads"]
DIGEST_PARTICIPANTS = DIGEST_METADATA.tables["thread_participants"]
DIGEST_ACTIONS = DIGEST_METADATA.tables["actions"]
DIGEST_APPROVALS = DIGEST_METADATA.tables["approvals"]
DIGESTS = DIGEST_METADATA.tables["digests"]
DIGEST_ITEMS = DIGEST_METADATA.tables["digest_items"]


class DigestSeeder:
    """Insert the owner, thread, action, and approval rows a digest reads."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._counter = 0

    def _identifier(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}-{self._counter}"

    async def owner(
        self,
        *,
        time_zone: str = "Etc/UTC",
        digest_hour: int = 9,
        channels: str = "push",
        quiet_start: str | None = None,
        quiet_end: str | None = None,
    ) -> str:
        user_id = self._identifier("user")
        async with self._database.session_scope() as session:
            await session.execute(
                insert(DIGEST_USERS).values(
                    id=user_id, email=f"{user_id}@example.test", time_zone=time_zone
                )
            )
            await session.execute(
                insert(DIGEST_PREFERENCES).values(
                    id=self._identifier("preference"),
                    user_id=user_id,
                    digest_hour=digest_hour,
                    channels=channels,
                    quiet_start=quiet_start,
                    quiet_end=quiet_end,
                )
            )
        return user_id

    async def thread(
        self,
        owner_id: str,
        *,
        status: str = "closed",
        last_message_at: datetime = NOW,
        closed_at: datetime | None = None,
        paused_at: datetime | None = None,
        pause_causes: list[str] | None = None,
    ) -> str:
        thread_id = self._identifier("thread")
        async with self._database.session_scope() as session:
            await session.execute(
                insert(DIGEST_THREADS).values(
                    id=thread_id,
                    kind="owner_shadow",
                    status=status,
                    pause_causes=[] if pause_causes is None else pause_causes,
                    paused_by_user_id=None,
                    paused_at=paused_at,
                    disclosure_state="labeled",
                    created_at=NOW,
                    last_message_at=last_message_at,
                    closed_at=closed_at,
                )
            )
            await session.execute(
                insert(DIGEST_PARTICIPANTS).values(
                    id=self._identifier("participant"),
                    thread_id=thread_id,
                    user_id=owner_id,
                    role="owner",
                    joined_at=NOW,
                )
            )
        return thread_id

    async def action(
        self,
        owner_id: str,
        thread_id: str,
        *,
        status: str = "executed",
        created_at: datetime = NOW,
        executed_at: datetime | None = NOW,
    ) -> str:
        action_id = self._identifier("action")
        async with self._database.session_scope() as session:
            await session.execute(
                insert(DIGEST_ACTIONS).values(
                    id=action_id,
                    thread_id=thread_id,
                    owner_user_id=owner_id,
                    category="messaging",
                    target_service="none",
                    description="Send a note.",
                    risk_level="low",
                    status=status,
                    failure_reason="The provider refused." if status == "failed" else None,
                    created_at=created_at,
                    executed_at=executed_at,
                )
            )
        return action_id

    async def approval(
        self,
        owner_id: str,
        action_id: str,
        *,
        status: str = "pending",
        created_at: datetime = NOW,
    ) -> str:
        approval_id = self._identifier("approval")
        async with self._database.session_scope() as session:
            await session.execute(
                insert(DIGEST_APPROVALS).values(
                    id=approval_id,
                    action_id=action_id,
                    owner_user_id=owner_id,
                    status=status,
                    created_at=created_at,
                    expires_at=created_at + timedelta(days=7),
                    decided_at=None,
                )
            )
        return approval_id

    async def digest(
        self,
        owner_id: str,
        *,
        period_end: datetime,
        state: str = "delivered",
    ) -> str:
        digest_id = self._identifier("digest")
        async with self._database.session_scope() as session:
            await session.execute(
                insert(DIGESTS).values(
                    id=digest_id,
                    user_id=owner_id,
                    period_start=period_end - timedelta(days=1),
                    period_end=period_end,
                    generated_at=NOW,
                    state=state,
                    delivered_at=None if state == "failed" else period_end,
                )
            )
        return digest_id

    async def digest_item(
        self,
        digest_id: str,
        *,
        category: str = "resolved_thread",
        target_type: str = "thread",
        target_id: str = "thread-old",
        occurred_at: datetime = NOW,
    ) -> str:
        item_id = self._identifier("item")
        async with self._database.session_scope() as session:
            await session.execute(
                insert(DIGEST_ITEMS).values(
                    id=item_id,
                    digest_id=digest_id,
                    category=category,
                    target_type=target_type,
                    target_id=target_id,
                    occurred_at=occurred_at,
                )
            )
        return item_id


@pytest.fixture
async def digest_database(tmp_path: Path) -> AsyncIterator[Database]:
    database = Database(f"sqlite+aiosqlite:///{tmp_path / 'digests.sqlite3'}")
    async with database.engine.begin() as connection:
        await connection.run_sync(DIGEST_METADATA.create_all)
    try:
        yield database
    finally:
        await database.dispose()


@pytest.fixture
def digest_seeder(digest_database: Database) -> DigestSeeder:
    return DigestSeeder(digest_database)


@pytest.fixture
def digest_jobs(
    digest_database: Database,
    fake_redis: FakeRedis,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
) -> DigestJobs:
    return DigestJobs(
        settings=DigestJobSettings(),
        database=digest_database,
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
        scheduler=scheduler,
        clock=notification_clock,
    )


# -- Analytics harness --------------------------------------------------------


class FakeWarehouse:
    """Record events that reach the warehouse boundary."""

    def __init__(self, *, error: Exception | None = None) -> None:
        self.error = error
        self.events: list[object] = []

    async def write(self, event: object) -> None:
        if self.error is not None:
            raise self.error
        self.events.append(event)


@pytest.fixture
def warehouse() -> FakeWarehouse:
    return FakeWarehouse()


@pytest.fixture
def make_analytics_jobs(
    fake_redis: FakeRedis,
    warehouse: FakeWarehouse,
) -> Callable[..., AnalyticsJobs]:
    def build(
        *,
        sample_decision: Callable[[object], bool] | None = None,
        guard: EffectKeyGuard | None = None,
        sink: FakeWarehouse | None = None,
    ) -> AnalyticsJobs:
        return AnalyticsJobs(
            settings=AnalyticsJobSettings(warehouse_url="https://warehouse.invalid"),
            guard=guard or EffectKeyGuard(fake_redis, ttl_seconds=3600),
            warehouse=sink or warehouse,
            sample_decision=sample_decision,
            clock=lambda: NOW,
        )

    return build


def telemetry_event(
    name: str = "account_created",
    payload: dict[str, object] | None = None,
    **overrides: object,
) -> dict[str, object]:
    """Build one schema-shaped event envelope."""
    event: dict[str, object] = {
        "event_id": "event-1",
        "name": name,
        "occurred_at": "2026-12-05T12:00:00.000Z",
        "user_id": "user-1",
        "anonymous_id": "anon-1",
        "session_id": "session-1",
        "platform": "web",
        "app_version": "1.0.0",
        "locale": "en-US",
        "payload": {"locale": "en-US"} if payload is None else payload,
    }
    event.update(overrides)
    return event


def analytics_envelope(
    event: dict[str, object],
    *,
    consent: bool = True,
    surface: str = "product",
    job_id: str = "job-analytics-1",
) -> Envelope:
    return make_envelope(
        ANALYTICS_INGEST_TOPIC,
        {"consentGranted": consent, "surface": surface, "event": event},
        job_id=job_id,
    )
# -- Deletion harness --------------------------------------------------------

DELETION_USERS = DELETION_METADATA.tables["users"]
DELETION_PASSKEYS = DELETION_METADATA.tables["passkey_credentials"]
DELETION_SHADOWS = DELETION_METADATA.tables["shadows"]
DELETION_MEMORIES = DELETION_METADATA.tables["shadow_memories"]
DELETION_THREADS = DELETION_METADATA.tables["threads"]
DELETION_PARTICIPANTS = DELETION_METADATA.tables["thread_participants"]
DELETION_MESSAGES = DELETION_METADATA.tables["messages"]
DELETION_HOLDS = DELETION_METADATA.tables["message_holds"]
DELETION_ACTIONS = DELETION_METADATA.tables["actions"]
DELETION_APPROVALS = DELETION_METADATA.tables["approvals"]
DELETION_CONNECTIONS = DELETION_METADATA.tables["connections"]
DELETION_REPORTS = DELETION_METADATA.tables["reports"]
DELETION_AUDIT = DELETION_METADATA.tables["audit_events"]
DELETION_FRIENDSHIPS = DELETION_METADATA.tables["friendships"]
DELETION_VOICES = DELETION_METADATA.tables["friendship_voices"]
DELETION_INVITES = DELETION_METADATA.tables["invites"]
DELETION_GROUPS = DELETION_METADATA.tables["friend_groups"]
DELETION_GROUP_MEMBERS = DELETION_METADATA.tables["friend_group_members"]
DELETION_BLOCKS = DELETION_METADATA.tables["blocks"]
DELETION_POLICY = DELETION_METADATA.tables["policy_rules"]
DELETION_PREFERENCES = DELETION_METADATA.tables["notification_preferences"]
DELETION_DIGESTS = DELETION_METADATA.tables["digests"]
DELETION_DIGEST_ITEMS = DELETION_METADATA.tables["digest_items"]


class FakePhotoStore:
    """Record photo-object deletions; optionally fail the first attempt."""

    def __init__(self, *, error: Exception | None = None, fail_times: int = 0) -> None:
        self.error = error
        self.fail_times = fail_times
        self.deleted: list[str] = []
        self.calls = 0

    async def delete(self, key: str) -> None:
        self.calls += 1
        if self.fail_times > 0:
            self.fail_times -= 1
            raise self.error or OSError("object store unavailable")
        if self.error is not None:
            raise self.error
        self.deleted.append(key)


@dataclass(frozen=True, slots=True)
class PurgeIds:
    user_id: str
    counterpart_id: str
    shadow_id: str
    thread_id: str
    human_message_id: str
    shadow_message_id: str
    counterpart_message_id: str
    report_id: str
    counterpart_report_id: str
    audit_id: str
    photo_key: str


class DeletionSeeder:
    """Insert one account and a row in every store the purge must reach."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._counter = 0

    def _identifier(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}-{self._counter}"

    async def account(
        self,
        *,
        email: str = "deleted@example.test",
        display_name: str = "Deleted Owner",
        scheduled_for: datetime | None = NOW,
        photo_key: str | None = "users/user-1/photo/one.jpg",
        status: str = "deleted",
    ) -> PurgeIds:
        user_id = self._identifier("user")
        counterpart_id = self._identifier("user")
        shadow_id = self._identifier("shadow")
        thread_id = self._identifier("thread")
        human_message_id = self._identifier("message")
        shadow_message_id = self._identifier("message")
        counterpart_message_id = self._identifier("message")
        action_id = self._identifier("action")
        friendship_out = self._identifier("friendship")
        friendship_in = self._identifier("friendship")
        report_id = self._identifier("report")
        counterpart_report_id = self._identifier("report")
        audit_id = self._identifier("audit")
        group_id = self._identifier("group")
        counterpart_group_id = self._identifier("group")
        digest_id = self._identifier("digest")

        async with self._database.session_scope() as session:
            for account_id, account_email, name in (
                (user_id, email, display_name),
                (counterpart_id, f"{counterpart_id}@example.test", "Counterpart"),
            ):
                await session.execute(
                    insert(DELETION_USERS).values(
                        id=account_id,
                        display_name=name,
                        email=account_email,
                        photo_url=photo_key if account_id == user_id else None,
                        locale="en-US",
                        time_zone="Etc/UTC",
                        role="user",
                        age_attested_at=NOW,
                        status=status if account_id == user_id else "active",
                        deletion_scheduled_for=(scheduled_for if account_id == user_id else None),
                        created_at=NOW,
                    )
                )
            await session.execute(
                insert(DELETION_PASSKEYS).values(id=self._identifier("passkey"), user_id=user_id)
            )
            await session.execute(insert(DELETION_SHADOWS).values(id=shadow_id, user_id=user_id))
            await session.execute(
                insert(DELETION_MEMORIES).values(id=self._identifier("memory"), shadow_id=shadow_id)
            )
            await session.execute(insert(DELETION_THREADS).values(id=thread_id, status="closed"))
            for participant_user in (user_id, counterpart_id):
                await session.execute(
                    insert(DELETION_PARTICIPANTS).values(
                        id=self._identifier("participant"),
                        thread_id=thread_id,
                        user_id=participant_user,
                        role="owner",
                    )
                )
            await session.execute(
                insert(DELETION_MESSAGES).values(
                    id=human_message_id,
                    thread_id=thread_id,
                    sender_type="human",
                    sender_user_id=user_id,
                    sender_shadow_id=None,
                )
            )
            await session.execute(
                insert(DELETION_MESSAGES).values(
                    id=shadow_message_id,
                    thread_id=thread_id,
                    sender_type="shadow",
                    sender_user_id=None,
                    sender_shadow_id=shadow_id,
                )
            )
            await session.execute(
                insert(DELETION_MESSAGES).values(
                    id=counterpart_message_id,
                    thread_id=thread_id,
                    sender_type="human",
                    sender_user_id=counterpart_id,
                    sender_shadow_id=None,
                )
            )
            await session.execute(
                insert(DELETION_HOLDS).values(
                    id=self._identifier("hold"),
                    message_id=shadow_message_id,
                    reviewed_by_user_id=None,
                )
            )
            await session.execute(
                insert(DELETION_ACTIONS).values(
                    id=action_id,
                    thread_id=thread_id,
                    actor_shadow_id=shadow_id,
                    owner_user_id=user_id,
                    idempotency_key=self._identifier("key"),
                )
            )
            await session.execute(
                insert(DELETION_APPROVALS).values(
                    id=self._identifier("approval"),
                    action_id=action_id,
                    owner_user_id=user_id,
                )
            )
            await session.execute(
                insert(DELETION_CONNECTIONS).values(
                    id=self._identifier("connection"), user_id=user_id
                )
            )
            await session.execute(
                insert(DELETION_FRIENDSHIPS).values(
                    id=friendship_out,
                    requester_id=user_id,
                    addressee_id=counterpart_id,
                    status="accepted",
                )
            )
            await session.execute(
                insert(DELETION_FRIENDSHIPS).values(
                    id=friendship_in,
                    requester_id=counterpart_id,
                    addressee_id=user_id,
                    status="pending",
                )
            )
            await session.execute(
                insert(DELETION_VOICES).values(
                    id=self._identifier("voice"),
                    user_id=user_id,
                    friendship_id=friendship_out,
                )
            )
            await session.execute(
                insert(DELETION_INVITES).values(
                    id=self._identifier("invite"),
                    owner_id=user_id,
                    invited_email="friend@example.test",
                    token_hash=self._identifier("token"),
                )
            )
            await session.execute(
                insert(DELETION_INVITES).values(
                    id=self._identifier("invite"),
                    owner_id=counterpart_id,
                    invited_email=email,
                    token_hash=self._identifier("token"),
                )
            )
            await session.execute(insert(DELETION_GROUPS).values(id=group_id, owner_id=user_id))
            await session.execute(
                insert(DELETION_GROUPS).values(id=counterpart_group_id, owner_id=counterpart_id)
            )
            await session.execute(
                insert(DELETION_GROUP_MEMBERS).values(
                    id=self._identifier("member"), group_id=group_id, user_id=counterpart_id
                )
            )
            await session.execute(
                insert(DELETION_GROUP_MEMBERS).values(
                    id=self._identifier("member"),
                    group_id=counterpart_group_id,
                    user_id=user_id,
                )
            )
            await session.execute(
                insert(DELETION_BLOCKS).values(
                    id=self._identifier("block"),
                    user_id=user_id,
                    blocked_user_id=counterpart_id,
                )
            )
            await session.execute(
                insert(DELETION_BLOCKS).values(
                    id=self._identifier("block"),
                    user_id=counterpart_id,
                    blocked_user_id=user_id,
                )
            )
            await session.execute(
                insert(DELETION_POLICY).values(id=self._identifier("rule"), user_id=user_id)
            )
            await session.execute(
                insert(DELETION_PREFERENCES).values(
                    id=self._identifier("preference"), user_id=user_id
                )
            )
            await session.execute(insert(DELETION_DIGESTS).values(id=digest_id, user_id=user_id))
            await session.execute(
                insert(DELETION_DIGEST_ITEMS).values(
                    id=self._identifier("item"), digest_id=digest_id
                )
            )
            await session.execute(
                insert(DELETION_REPORTS).values(
                    id=report_id,
                    reporter_user_id=user_id,
                    reporter_ref=self._identifier("ref"),
                    thread_id=thread_id,
                    message_id=counterpart_message_id,
                    category="harassment",
                    detail="The account's report.",
                    status="open",
                    created_at=NOW,
                )
            )
            await session.execute(
                insert(DELETION_REPORTS).values(
                    id=counterpart_report_id,
                    reporter_user_id=counterpart_id,
                    reporter_ref=self._identifier("ref"),
                    thread_id=thread_id,
                    message_id=human_message_id,
                    category="spam",
                    detail="The counterpart's report.",
                    status="open",
                    created_at=NOW,
                )
            )
            await session.execute(
                insert(DELETION_AUDIT).values(
                    id=audit_id,
                    actor_id="system",
                    actor_role="system",
                    action="suspend_shadow",
                    target_type="user",
                    target_id=user_id,
                    reason="A privileged action.",
                    created_at=NOW,
                )
            )

        return PurgeIds(
            user_id=user_id,
            counterpart_id=counterpart_id,
            shadow_id=shadow_id,
            thread_id=thread_id,
            human_message_id=human_message_id,
            shadow_message_id=shadow_message_id,
            counterpart_message_id=counterpart_message_id,
            report_id=report_id,
            counterpart_report_id=counterpart_report_id,
            audit_id=audit_id,
            photo_key=photo_key or "",
        )


@pytest.fixture
async def deletion_database(tmp_path: Path) -> AsyncIterator[Database]:
    database = Database(f"sqlite+aiosqlite:///{tmp_path / 'deletion.sqlite3'}")

    @event.listens_for(database.engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with database.engine.begin() as connection:
        await connection.run_sync(DELETION_METADATA.create_all)
    try:
        yield database
    finally:
        await database.dispose()


@pytest.fixture
def deletion_seeder(deletion_database: Database) -> DeletionSeeder:
    return DeletionSeeder(deletion_database)


@pytest.fixture
def photo_store() -> FakePhotoStore:
    return FakePhotoStore()


@pytest.fixture
def deletion_jobs(
    deletion_database: Database,
    fake_redis: FakeRedis,
    notification_clock: MutableClock,
    scheduler: FakeScheduler,
    photo_store: FakePhotoStore,
) -> DeletionJobs:
    return DeletionJobs(
        settings=DeletionJobSettings(),
        database=deletion_database,
        guard=EffectKeyGuard(fake_redis, ttl_seconds=3600),
        scheduler=scheduler,
        photos=photo_store,
        sessions=RedisRefreshSessions(fake_redis),
        clock=notification_clock,
    )
