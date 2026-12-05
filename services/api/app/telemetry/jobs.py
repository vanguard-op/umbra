"""Publish internal worker jobs from the API producers.

The API and ``services/workers`` share one internal queue: a Redis sorted set per
topic (``worker:queue:<topic>``) holding a JSON envelope, scored by the instant
the job becomes due (P1-04). Worker queue envelopes stay internal code, so this
module mirrors the shape ``workers.envelope.Envelope`` validates; a change on
either side is one coordinated change.

A producer publishes only inside the transaction that commits the row the job
names, or immediately after it, and reuses one stable effect key for a
redelivery (the notification id or the analytics event id). The worker claims that
same key before its first write, so a duplicate publish produces no second
message or stored event.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.telemetry.logging import current_correlation_id

JOB_QUEUE_PREFIX = "worker:queue:"
ANALYTICS_INGEST_TOPIC = "analytics.ingest"
NOTIFICATION_DELIVERY_TOPIC = "notifications.deliver"

_MAX_JOB_ID_LENGTH = 64
_MAX_CORRELATION_ID_LENGTH = 120


class JobQueueUnavailable(Exception):
    """The queue could not accept a job, so the producer can fall back safely."""


class WorkerJobEnvelope(BaseModel):
    """The inbound job shape ``workers.envelope.Envelope`` validates."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    job_id: str = Field(min_length=1, max_length=_MAX_JOB_ID_LENGTH)
    topic: str = Field(min_length=1, max_length=120)
    attempt: int = Field(default=1, ge=1, le=100)
    correlation_id: str = Field(min_length=1, max_length=_MAX_CORRELATION_ID_LENGTH)
    occurred_at: datetime
    payload: dict[str, Any]

    def to_json(self) -> str:
        """Serialize exactly as the consumer parses it."""
        return self.model_dump_json()


class JobQueue(Protocol):
    """The publish operation a producer depends on; tests replace it."""

    async def publish(
        self,
        *,
        topic: str,
        job_id: str,
        payload: dict[str, Any],
        occurred_at: datetime,
        correlation_id: str | None = None,
    ) -> None: ...


def _correlation_id(value: str | None) -> str:
    """Reuse the request correlation id, or mint one outside a request."""
    return (value or current_correlation_id() or uuid4().hex)[
        :_MAX_CORRELATION_ID_LENGTH
    ]


def _as_utc(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


class RedisJobQueue:
    """Publish worker jobs on the Redis sorted set the consumer claims from."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def publish(
        self,
        *,
        topic: str,
        job_id: str,
        payload: dict[str, Any],
        occurred_at: datetime,
        correlation_id: str | None = None,
    ) -> None:
        """Add one job to ``topic`` at its due instant."""
        at = _as_utc(occurred_at)
        envelope = WorkerJobEnvelope(
            job_id=job_id,
            topic=topic,
            correlation_id=_correlation_id(correlation_id),
            occurred_at=at,
            payload=payload,
        )
        try:
            await self._redis.zadd(
                f"{JOB_QUEUE_PREFIX}{topic}",
                {envelope.to_json(): at.timestamp()},
            )
        except RedisError as exc:
            raise JobQueueUnavailable("the worker queue is unavailable") from exc


__all__ = [
    "ANALYTICS_INGEST_TOPIC",
    "JOB_QUEUE_PREFIX",
    "NOTIFICATION_DELIVERY_TOPIC",
    "JobQueue",
    "JobQueueUnavailable",
    "RedisJobQueue",
    "WorkerJobEnvelope",
]
