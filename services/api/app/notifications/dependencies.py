"""Composition for the notification routes and dispatcher.

Routers depend on the service, never on a session or a store. The dispatcher is
built with the transactional email adapter this process owns; the push adapter
belongs to the notification worker (issue #70), which holds device-token
registration and the APNs/FCM client. An absent adapter is a recorded delivery
failure, never an unhandled exception.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis

from app.gateway.dependencies import get_database
from app.gateway.redis import get_redis
from app.notifications.clients import SmtpTransactionalEmailClient
from app.notifications.config import NotificationSettings, get_notification_settings
from app.notifications.dispatch import NotificationDispatcher
from app.notifications.jobs import (
    RedisDigestRebuildQueue,
    RedisNotificationJobQueue,
)
from app.notifications.service import NotificationService
from app.persistence.database import Database
from app.telemetry.jobs import RedisJobQueue


def _build_dispatcher(settings: NotificationSettings) -> NotificationDispatcher:
    return NotificationDispatcher(
        settings=settings,
        email=SmtpTransactionalEmailClient.from_settings(settings),
    )


def get_notification_dispatcher(
    settings: Annotated[NotificationSettings, Depends(get_notification_settings)],
) -> NotificationDispatcher:
    """Return a dispatcher wired to the configured boundaries."""
    return _build_dispatcher(settings)


def get_notification_job_queue(
    redis: Annotated[Redis, Depends(get_redis)],
) -> RedisNotificationJobQueue:
    """Return the publisher for the notification worker's delivery topic."""
    return RedisNotificationJobQueue(RedisJobQueue(redis))


NotificationJobQueueDep = Annotated[
    RedisNotificationJobQueue, Depends(get_notification_job_queue)
]


def get_digest_rebuild_queue(
    redis: Annotated[Redis, Depends(get_redis)],
) -> RedisDigestRebuildQueue:
    """Return the publisher for the notification worker's digest rebuild topic."""
    return RedisDigestRebuildQueue(RedisJobQueue(redis))


DigestRebuildQueueDep = Annotated[
    RedisDigestRebuildQueue, Depends(get_digest_rebuild_queue)
]


def get_notification_service(
    database: Annotated[Database, Depends(get_database)],
    dispatcher: Annotated[NotificationDispatcher, Depends(get_notification_dispatcher)],
    settings: Annotated[NotificationSettings, Depends(get_notification_settings)],
    jobs: Annotated[RedisNotificationJobQueue, Depends(get_notification_job_queue)],
    digest_jobs: Annotated[RedisDigestRebuildQueue, Depends(get_digest_rebuild_queue)],
) -> NotificationService:
    """Build the notification service around the process database and job queues."""
    return NotificationService(
        database=database,
        dispatcher=dispatcher,
        settings=settings,
        jobs=jobs,
        digest_jobs=digest_jobs,
    )


NotificationServiceDep = Annotated[NotificationService, Depends(get_notification_service)]


__all__ = [
    "DigestRebuildQueueDep",
    "NotificationJobQueueDep",
    "NotificationServiceDep",
    "get_notification_dispatcher",
    "get_notification_job_queue",
    "get_notification_service",
]
