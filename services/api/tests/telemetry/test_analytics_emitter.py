"""The API analytics emitter (EVT-001 to EVT-038; analytics.md taxonomy).

The emitter carries the common envelope and the event payload the worker
validates, publishes one analytics job per event, and never fails the product
action when the queue is unavailable.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

import pytest

from app.telemetry.events import AnalyticsEmitter, AnalyticsPlatform, AnalyticsSurface
from app.telemetry.jobs import ANALYTICS_INGEST_TOPIC, JobQueueUnavailable

_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")


class RecordingQueue:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.published: list[dict[str, Any]] = []

    async def publish(self, **kwargs: Any) -> None:
        if self.fail:
            raise JobQueueUnavailable("queue is down")
        self.published.append(kwargs)


async def test_publish_carries_the_worker_event_shape() -> None:
    queue = RecordingQueue()
    emitter = AnalyticsEmitter(queue, app_version="2026.12.5")

    await emitter.publish(
        "EVT-005",
        user_id="user-1",
        session_id="session-1",
        locale="en-GB",
        properties={"status": "pending"},
        correlation_id="correlation-1",
        occurred_at=datetime(2026, 12, 5, 9, 0, tzinfo=UTC),
    )

    assert len(queue.published) == 1
    job = queue.published[0]
    assert job["topic"] == ANALYTICS_INGEST_TOPIC
    assert job["occurred_at"] == datetime(2026, 12, 5, 9, 0, tzinfo=UTC)
    assert job["correlation_id"] == "correlation-1"
    payload = job["payload"]
    assert payload["consentGranted"] is True
    assert payload["surface"] == AnalyticsSurface.PRODUCT.value
    event = payload["event"]
    assert event["name"] == "invite_sent"
    assert event["user_id"] == "user-1"
    assert event["anonymous_id"] == "server"
    assert event["session_id"] == "session-1"
    assert event["platform"] == AnalyticsPlatform.WEB.value
    assert event["app_version"] == "2026.12.5"
    assert event["locale"] == "en-GB"
    assert event["payload"] == {"status": "pending"}
    assert _TIMESTAMP.match(event["occurred_at"])
    assert job["job_id"] == f"analytics:{event['event_id']}"


async def test_emit_schedules_publication_and_drain_waits_for_it() -> None:
    queue = RecordingQueue()
    emitter = AnalyticsEmitter(queue, app_version="test")

    first = emitter.emit(
        "EVT-001",
        user_id="user-1",
        session_id=None,
        locale="en-US",
        properties={"locale": "en-US"},
    )
    second = emitter.emit(
        "EVT-001",
        user_id="user-1",
        session_id=None,
        locale="en-US",
        properties={"locale": "en-US"},
    )
    await emitter.drain()

    assert first is None
    assert second is None
    assert len(queue.published) == 2
    assert (
        queue.published[0]["payload"]["event"]["event_id"]
        != queue.published[1]["payload"]["event"]["event_id"]
    )
    # A server event without a client session still names a pseudonymous session.
    event = queue.published[0]["payload"]["event"]
    assert event["session_id"] == "server"


async def test_unknown_taxonomy_id_is_rejected() -> None:
    emitter = AnalyticsEmitter(RecordingQueue(), app_version="test")

    with pytest.raises(ValueError):
        emitter.emit(
            "EVT-999",
            user_id="user-1",
            session_id="session-1",
            locale="en-US",
            properties={},
        )


async def test_a_queue_failure_is_logged_not_raised(caplog) -> None:
    emitter = AnalyticsEmitter(RecordingQueue(fail=True), app_version="test")

    emitter.emit(
        "EVT-002",
        user_id="user-1",
        session_id="session-1",
        locale="en-US",
        properties={"status": "active"},
    )
    await emitter.drain()

    warnings = [
        record for record in caplog.records if record.message == "analytics event was not published"
    ]
    assert len(warnings) == 1
    assert warnings[0].eventName == "age_attested"
