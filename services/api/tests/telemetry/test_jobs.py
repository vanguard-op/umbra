"""The internal worker queue envelope (P1-04).

The API producers and ``services/workers`` share one Redis sorted-set queue. A
producer writes the exact envelope the consumer validates, scores it at the due
instant, and reuses the request correlation id.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest
from redis.exceptions import RedisError

from app.telemetry.jobs import (
    JOB_QUEUE_PREFIX,
    NOTIFICATION_DELIVERY_TOPIC,
    JobQueueUnavailable,
    RedisJobQueue,
)


class RecordingRedis:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.members: dict[str, dict[str, float]] = {}

    async def zadd(self, key: str, mapping: dict[str, float]) -> int:
        if self.fail:
            raise RedisError("redis is down")
        self.members.setdefault(key, {}).update(mapping)
        return len(mapping)


async def test_publish_writes_the_worker_envelope() -> None:
    redis = RecordingRedis()
    queue = RedisJobQueue(redis)  # type: ignore[arg-type]
    occurred_at = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)

    await queue.publish(
        topic=NOTIFICATION_DELIVERY_TOPIC,
        job_id="invite:abc",
        payload={"notificationId": "invite:abc"},
        occurred_at=occurred_at,
        correlation_id="correlation-1",
    )

    queued = redis.members[f"{JOB_QUEUE_PREFIX}{NOTIFICATION_DELIVERY_TOPIC}"]
    member, score = next(iter(queued.items()))
    assert score == occurred_at.timestamp()
    envelope = json.loads(member)
    assert set(envelope) == {
        "job_id",
        "topic",
        "attempt",
        "correlation_id",
        "occurred_at",
        "payload",
    }
    assert envelope["job_id"] == "invite:abc"
    assert envelope["topic"] == NOTIFICATION_DELIVERY_TOPIC
    assert envelope["attempt"] == 1
    assert envelope["correlation_id"] == "correlation-1"
    assert envelope["payload"] == {"notificationId": "invite:abc"}


async def test_publish_reports_an_unavailable_queue() -> None:
    queue = RedisJobQueue(RecordingRedis(fail=True))  # type: ignore[arg-type]

    with pytest.raises(JobQueueUnavailable):
        await queue.publish(
            topic=NOTIFICATION_DELIVERY_TOPIC,
            job_id="invite:abc",
            payload={},
            occurred_at=datetime.now(UTC),
        )
