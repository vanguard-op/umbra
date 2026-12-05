"""Producer-to-worker binding for the notification and analytics topics.

The API publishes the envelope; the worker job module from ``services/workers``
consumes it. This suite binds the two sides so a change to either payload shape
fails here instead of only in a deployment.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from app.notifications.dispatch import NotificationKind
from app.notifications.jobs import NotificationJob, RedisNotificationJobQueue
from app.telemetry.events import AnalyticsEmitter
from app.telemetry.jobs import RedisJobQueue
from workers.db import Database
from workers.envelope import Envelope
from workers.idempotency import EffectKeyGuard
from workers.jobs.analytics import AnalyticsJobs, AnalyticsJobSettings
from workers.jobs.notifications import (
    EmailMessage,
    NotificationJobs,
    NotificationJobSettings,
)

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


class FakeScheduler:
    def __init__(self) -> None:
        self.scheduled: list[tuple[str, float]] = []

    async def enqueue(
        self, topic: str, envelope: Envelope, *, delay_seconds: float = 0.0
    ) -> None:
        self.scheduled.append((topic, delay_seconds))


class RecordingEmailClient:
    def __init__(self) -> None:
        self.messages: list[EmailMessage] = []

    async def send(self, message: EmailMessage) -> str:
        self.messages.append(message)
        return "email-receipt"


class RecordingWarehouse:
    def __init__(self) -> None:
        self.events: list[Any] = []

    async def write(self, event: Any) -> None:
        self.events.append(event)


def _queued(fake_redis, topic: str) -> Envelope:
    bucket = fake_redis.sorted[f"worker:queue:{topic}"]
    assert len(bucket) == 1
    member = next(iter(bucket))
    assert json.loads(member)
    return Envelope.model_validate_json(member)


async def test_an_invite_is_delivered_by_the_notification_worker(
    fake_redis,
) -> None:
    publisher = RedisNotificationJobQueue(RedisJobQueue(fake_redis))
    await publisher.enqueue(
        NotificationJob(
            notification_id="invite:single-use",
            kind=NotificationKind.INVITE,
            user_id="owner-1",
            email_to="friend@example.test",
            variables={
                "inviter": "Dana Whitfield",
                "link": "https://app.umbra.test/invite/single-use-token",
            },
        ),
        occurred_at=NOW,
    )
    envelope = _queued(fake_redis, "notifications.deliver")

    email = RecordingEmailClient()
    jobs = NotificationJobs(
        settings=NotificationJobSettings(),
        database=Database("sqlite+aiosqlite://"),
        guard=EffectKeyGuard(fake_redis, ttl_seconds=60),
        scheduler=FakeScheduler(),
        email=email,
    )
    await jobs.handle_delivery(envelope)

    assert len(email.messages) == 1
    message = email.messages[0]
    assert message.to == "friend@example.test"
    assert message.subject == "You're invited to Umbra"
    assert "Dana Whitfield" in message.text
    assert "https://app.umbra.test/invite/single-use-token" in message.text


async def test_an_emitted_event_reaches_the_analytics_worker(
    fake_redis,
) -> None:
    emitter = AnalyticsEmitter(RedisJobQueue(fake_redis), app_version="2026.12.5")
    await emitter.publish(
        "EVT-023",
        user_id="user-1",
        session_id="session-1",
        locale="en-US",
        properties={"category": "harassment"},
        occurred_at=NOW,
    )
    envelope = _queued(fake_redis, "analytics.ingest")

    warehouse = RecordingWarehouse()
    jobs = AnalyticsJobs(
        settings=AnalyticsJobSettings(warehouse_url=None),
        guard=EffectKeyGuard(fake_redis, ttl_seconds=60),
        warehouse=warehouse,
    )
    await jobs.handle_ingest(envelope)

    assert len(warehouse.events) == 1
    event = warehouse.events[0]
    assert event.name.value == "report_submitted"
    assert event.user_id == "user-1"
    assert event.payload == {"category": "harassment"}


async def test_the_analytics_job_is_idempotent_on_the_event_id(
    fake_redis,
) -> None:
    emitter = AnalyticsEmitter(RedisJobQueue(fake_redis), app_version="2026.12.5")
    await emitter.publish(
        "EVT-005",
        user_id="user-1",
        session_id="session-1",
        locale="en-US",
        properties={"status": "pending"},
        occurred_at=NOW,
    )
    envelope = _queued(fake_redis, "analytics.ingest")

    warehouse = RecordingWarehouse()
    guard = EffectKeyGuard(fake_redis, ttl_seconds=60)
    jobs = AnalyticsJobs(
        settings=AnalyticsJobSettings(warehouse_url=None),
        guard=guard,
        warehouse=warehouse,
    )
    await jobs.handle_ingest(envelope)
    await jobs.handle_ingest(envelope)

    assert len(warehouse.events) == 1
