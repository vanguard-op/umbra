"""The only worker process entrypoint.

Reads ``WORKER_QUEUES``, registers a handler for every configured topic, starts
one consumer loop per topic against the Redis queue, and drains in-flight work
before exiting on ``SIGTERM`` or ``SIGINT``. It holds no job logic.
"""

from __future__ import annotations

import asyncio
import logging
import signal

from redis.asyncio import Redis

from workers.adapters import build_provider_adapters
from workers.config import Settings, get_settings
from workers.consumer import Consumer, RedisQueue
from workers.db import Database
from workers.dispatch import HandlerRegistry
from workers.idempotency import EffectKeyGuard
from workers.jobs.analytics import (
    AnalyticsJobs,
    AnalyticsJobSettings,
    WarehouseSink,
)
from workers.jobs.deletion import (
    DeletionJobs,
    DeletionJobSettings,
    PhotoStore,
    RedisRefreshSessions,
    RefreshSessions,
    enqueue_deletion_tick,
)
from workers.jobs.digests import DigestJobs, DigestJobSettings, enqueue_digest_tick
from workers.jobs.notifications import (
    EmailClient,
    JobScheduler,
    NotificationChannel,
    NotificationJobs,
    NotificationJobSettings,
    PushClient,
)
from workers.jobs.safety import (
    SAFETY_CHECK_TOPIC,
    SAFETY_RELEASE_TOPIC,
    SafetyJobs,
)
from workers.logging import configure_logging


def build_registry(
    settings: Settings,
    *,
    database: Database,
    guard: EffectKeyGuard,
    scheduler: JobScheduler,
    push: PushClient | None = None,
    email: EmailClient | None = None,
    warehouse: WarehouseSink | None = None,
    photos: PhotoStore | None = None,
    sessions: RefreshSessions | None = None,
) -> HandlerRegistry:
    """Register every configured topic, failing boot when one has no handler.

    Safety keeps the classifier settings it already declares. The notification
    and analytics budgets come from :class:`workers.config.Settings`, so the job
    modules carry no period, channel, or sampling literal.
    """
    safety = SafetyJobs(settings=settings, database=database, guard=guard)
    notifications = NotificationJobs(
        settings=NotificationJobSettings(
            push_timeout_seconds=settings.notification_push_timeout_seconds,
            email_timeout_seconds=settings.notification_email_timeout_seconds,
            default_channels=NotificationChannel(
                settings.notification_default_channels
            ),
        ),
        database=database,
        guard=guard,
        scheduler=scheduler,
        push=push,
        email=email,
    )
    analytics = AnalyticsJobs(
        settings=AnalyticsJobSettings(
            warehouse_url=settings.analytics_warehouse_url,
            warehouse_timeout_seconds=settings.analytics_warehouse_timeout_seconds,
            delivery_sample_rate=settings.analytics_delivery_sample_rate,
        ),
        guard=guard,
        warehouse=warehouse,
    )
    digests = DigestJobs(
        settings=DigestJobSettings(
            retention_days=settings.digest_retention_days,
        ),
        database=database,
        guard=guard,
        scheduler=scheduler,
    )
    deletion = DeletionJobs(
        settings=DeletionJobSettings(
            account_batch_size=settings.deletion_batch_size,
            schedule_interval_seconds=settings.deletion_schedule_interval_seconds,
        ),
        database=database,
        guard=guard,
        scheduler=scheduler,
        photos=photos,
        sessions=sessions,
    )
    registry = HandlerRegistry(
        {
            SAFETY_CHECK_TOPIC: safety.handle_check,
            SAFETY_RELEASE_TOPIC: safety.handle_release,
            **notifications.handlers(),
            **analytics.handlers(),
            **digests.handlers(),
            **deletion.handlers(),
        }
    )
    registry.validate(settings.queues)
    return registry


def build_consumers(
    settings: Settings,
    registry: HandlerRegistry,
    queue: RedisQueue,
) -> dict[str, Consumer]:
    """Create one consumer loop per configured topic."""
    return {
        topic: Consumer(settings=settings, registry=registry, queue=queue)
        for topic in settings.queues
    }


async def run() -> None:
    """Start one consumer loop per configured topic."""
    settings = get_settings()
    configure_logging(settings.log_level)
    logger = logging.getLogger("workers")

    # Compose the provider adapters before opening a connection: a deployed
    # profile with a missing credential fails boot instead of dropping jobs.
    adapters = build_provider_adapters(settings)
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    database = Database(settings.database_url)
    guard = EffectKeyGuard(redis, ttl_seconds=settings.effect_key_ttl_seconds)
    queue = RedisQueue(redis)
    registry = build_registry(
        settings,
        database=database,
        guard=guard,
        scheduler=queue,
        push=adapters.push,
        email=adapters.email,
        warehouse=adapters.warehouse,
        photos=adapters.photos,
        sessions=RedisRefreshSessions(redis),
    )
    consumers = build_consumers(settings, registry, queue)
    # Seed the hourly triggers; each tick queues its own successor.
    await enqueue_digest_tick(queue)
    await enqueue_deletion_tick(queue)

    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        for consumer in consumers.values():
            loop.add_signal_handler(signum, consumer.stop)

    logger.info("worker started", extra={"topics": settings.queues})
    tasks = [
        asyncio.create_task(consumer.run([topic]))
        for topic, consumer in consumers.items()
    ]
    try:
        await asyncio.gather(*tasks)
    finally:
        for consumer in consumers.values():
            consumer.stop()
        await asyncio.gather(*tasks, return_exceptions=True)
        logger.info("worker stopped")
        await database.dispose()
        await redis.aclose()


def main() -> None:
    """Run the worker process."""
    asyncio.run(run())


if __name__ == "__main__":
    main()
