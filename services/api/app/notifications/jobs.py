"""Publish notification delivery and digest rebuild jobs for the worker.

The API notification service writes the job; the worker in ``services/workers``
owns preference-aware push and email delivery (FEAT-003). The payload mirrors
``workers.jobs.notifications.NotificationDeliveryPayload``: copy is resolved from
the worker's template by kind, so a variable value and a rendered body never enter
this module.

``notificationId`` is the worker's effect key. It is deterministic for an invite
(the single-use token hash), so a repeated publish of the same invitation
produces no second email.

A digest retry is a hand-off to the notification worker's digest builder: the API
publishes one rebuild job keyed by the failed digest, so a repeated retry never
builds the same digest twice (FEAT-012, Screen 27). The builder and its scheduled
trigger are a separate implementation; this module owns only the hand-off shape.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol

from app.notifications.dispatch import NotificationKind
from app.telemetry.jobs import NOTIFICATION_DELIVERY_TOPIC, JobQueue

DIGEST_REBUILD_TOPIC = "digests.rebuild"


@dataclass(frozen=True, slots=True)
class NotificationJob:
    """One notification the worker should deliver."""

    notification_id: str
    kind: NotificationKind
    user_id: str
    digest_id: str | None = None
    email_to: str | None = None
    variables: Mapping[str, str] = field(default_factory=dict)
    data: Mapping[str, str] = field(default_factory=dict)
    urgent: bool = False

    def payload(self) -> dict[str, object]:
        """Render the worker's camelCase payload."""
        payload: dict[str, object] = {
            "notificationId": self.notification_id,
            "kind": self.kind.value,
            "userId": self.user_id,
            "emailTo": self.email_to,
            "variables": dict(self.variables),
            "data": dict(self.data),
            "urgent": self.urgent,
        }
        if self.digest_id is not None:
            payload["digestId"] = self.digest_id
        return payload


class NotificationJobQueue(Protocol):
    """The notification topic a producer may publish to."""

    async def enqueue(
        self, job: NotificationJob, *, occurred_at: datetime | None = None
    ) -> None: ...


class RedisNotificationJobQueue:
    """Publish notification jobs on the worker's Redis topic."""

    def __init__(self, queue: JobQueue) -> None:
        self._queue = queue

    async def enqueue(
        self, job: NotificationJob, *, occurred_at: datetime | None = None
    ) -> None:
        await self._queue.publish(
            topic=NOTIFICATION_DELIVERY_TOPIC,
            job_id=job.notification_id,
            payload=job.payload(),
            occurred_at=occurred_at or datetime.now(UTC),
        )


@dataclass(frozen=True, slots=True)
class DigestRebuildJob:
    """One request to rebuild a failed digest for its owner."""

    digest_id: str
    user_id: str
    period_start: datetime
    period_end: datetime

    @property
    def job_id(self) -> str:
        """Return the stable effect key: one rebuild per failed digest."""
        return f"digest-rebuild:{self.digest_id}"

    def payload(self) -> dict[str, object]:
        """Render the worker's camelCase payload with ISO-8601 instants."""
        return {
            "digestId": self.digest_id,
            "userId": self.user_id,
            "periodStart": self.period_start.isoformat(),
            "periodEnd": self.period_end.isoformat(),
            "reason": "retry",
        }


class DigestRebuildQueue(Protocol):
    """The digest-rebuild topic a retry may publish to."""

    async def enqueue(
        self, job: DigestRebuildJob, *, occurred_at: datetime | None = None
    ) -> None: ...


class RedisDigestRebuildQueue:
    """Publish digest rebuild jobs on the notification worker's Redis topic."""

    def __init__(self, queue: JobQueue) -> None:
        self._queue = queue

    async def enqueue(
        self, job: DigestRebuildJob, *, occurred_at: datetime | None = None
    ) -> None:
        await self._queue.publish(
            topic=DIGEST_REBUILD_TOPIC,
            job_id=job.job_id,
            payload=job.payload(),
            occurred_at=occurred_at or datetime.now(UTC),
        )


__all__ = [
    "DIGEST_REBUILD_TOPIC",
    "DigestRebuildJob",
    "DigestRebuildQueue",
    "NotificationJob",
    "NotificationJobQueue",
    "RedisDigestRebuildQueue",
    "RedisNotificationJobQueue",
]