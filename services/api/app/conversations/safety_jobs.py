"""Publish the safety worker topics from the write paths that gate delivery.

FEAT-011 splits the safety path in two: this process stores a message and pauses
on the decision, while the safety worker in ``services/workers`` classifies it
and opens the reviewer case. The producer and consumer share one internal queue:
a Redis sorted set per topic (``worker:queue:<topic>``) holding a JSON envelope.
Worker queue envelopes stay internal code (Phase 1 planning, P1-04), so the
envelope and its two payloads mirror the versions the worker validates; a change
on either side is one coordinated change.

A check is published only after the message, thread, sender type, and participant
age status are known, because those are the classification inputs FEAT-011
declares. The message body and thread are read back from the committed row, the
sender type is the row's ``senderType``, and every account that can hold a thread
has passed the adult age attestation, so the status is ``adult``. The payload the
worker accepts carries the message identifier and the direction; the worker reads
the remaining inputs from the message it names.

Publication is injected as a port: the production adapter writes to Redis and
raises :class:`SafetyJobsUnavailable` when the queue cannot accept a job, so the
caller can refuse the write instead of sending unchecked.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Protocol
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.telemetry.logging import current_correlation_id

SAFETY_CHECK_TOPIC = "safety.check"
SAFETY_RELEASE_TOPIC = "safety.release"

# The consumer claims from ``worker:queue:<topic>`` sorted sets; membership is
# removed only after the handler's transaction commits.
_QUEUE_PREFIX = "worker:queue:"
_MAX_JOB_ID_LENGTH = 64
_MAX_CORRELATION_ID_LENGTH = 120

PARTICIPANT_AGE_ADULT = "adult"


class SafetyDirection(StrEnum):
    """Direction of a checked message relative to the shadow that runs the turn."""

    INCOMING = "incoming"
    OUTGOING = "outgoing"


@dataclass(frozen=True)
class SafetyCheckContext:
    """The FEAT-011 inputs a check is published for.

    The body and thread context travel through the committed message the
    ``message_id`` names; this record proves the producer resolved the message,
    thread, sender type, and participant age status before publishing.
    """

    message_id: str
    thread_id: str
    sender_type: str
    direction: SafetyDirection
    participant_age_status: str


class SafetyJobQueue(Protocol):
    """The safety topics a conversation or admin write path may publish."""

    async def enqueue_check(
        self, context: SafetyCheckContext, *, occurred_at: datetime
    ) -> None: ...

    async def enqueue_release(self, *, hold_id: str, occurred_at: datetime) -> None: ...


class SafetyJobsUnavailable(Exception):
    """The queue could not accept a job, so the caller must not proceed."""


class _JobEnvelope(BaseModel):
    """The inbound job shape ``workers.envelope.Envelope`` validates."""

    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(min_length=1, max_length=_MAX_JOB_ID_LENGTH)
    topic: str
    attempt: int = 1
    correlation_id: str = Field(min_length=1, max_length=_MAX_CORRELATION_ID_LENGTH)
    occurred_at: datetime
    payload: dict[str, Any]

    def to_json(self) -> str:
        """Serialize exactly as the consumer parses it."""
        return self.model_dump_json()


class _SafetyCheckPayload(BaseModel):
    """The payload ``workers.jobs.safety.SafetyCheckPayload`` validates."""

    model_config = ConfigDict(extra="forbid")

    messageId: str = Field(min_length=1, max_length=36)
    direction: SafetyDirection


class _SafetyReleasePayload(BaseModel):
    """The payload ``workers.jobs.safety.SafetyReleasePayload`` validates."""

    model_config = ConfigDict(extra="forbid")

    holdId: str = Field(min_length=1, max_length=36)


def _correlation_id() -> str:
    """Reuse the request correlation id, or mint one outside a request."""
    return (current_correlation_id() or uuid4().hex)[:_MAX_CORRELATION_ID_LENGTH]


class RedisSafetyJobQueue:
    """Publish safety jobs on the Redis sorted set the worker consumes."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def enqueue_check(
        self, context: SafetyCheckContext, *, occurred_at: datetime
    ) -> None:
        """Queue one classification for the message the context names."""
        payload = _SafetyCheckPayload(
            messageId=context.message_id, direction=context.direction
        )
        await self._publish(
            topic=SAFETY_CHECK_TOPIC,
            job_id=f"safety-check:{context.message_id}",
            payload=payload.model_dump(mode="json"),
            occurred_at=occurred_at,
        )

    async def enqueue_release(self, *, hold_id: str, occurred_at: datetime) -> None:
        """Queue the delivery of a reviewer's cleared or blocked hold."""
        payload = _SafetyReleasePayload(holdId=hold_id)
        await self._publish(
            topic=SAFETY_RELEASE_TOPIC,
            job_id=f"safety-release:{hold_id}",
            payload=payload.model_dump(mode="json"),
            occurred_at=occurred_at,
        )

    async def _publish(
        self,
        *,
        topic: str,
        job_id: str,
        payload: dict[str, Any],
        occurred_at: datetime,
    ) -> None:
        at = occurred_at if occurred_at.tzinfo is not None else occurred_at.replace(tzinfo=UTC)
        envelope = _JobEnvelope(
            job_id=job_id,
            topic=topic,
            correlation_id=_correlation_id(),
            occurred_at=at,
            payload=payload,
        )
        try:
            await self._redis.zadd(
                f"{_QUEUE_PREFIX}{topic}",
                {envelope.to_json(): at.timestamp()},
            )
        except RedisError as exc:
            raise SafetyJobsUnavailable("the safety queue is unavailable") from exc


__all__ = [
    "PARTICIPANT_AGE_ADULT",
    "SAFETY_CHECK_TOPIC",
    "SAFETY_RELEASE_TOPIC",
    "RedisSafetyJobQueue",
    "SafetyCheckContext",
    "SafetyDirection",
    "SafetyJobQueue",
    "SafetyJobsUnavailable",
]
