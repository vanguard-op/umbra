"""The only worker process entrypoint.

Reads ``WORKER_QUEUES``, registers a handler for every configured topic, starts
the shared consumer loop against Redis, and drains in-flight work before exiting
on ``SIGTERM`` or ``SIGINT``. It holds no job logic.
"""

from __future__ import annotations

import asyncio
import logging
import signal

from redis.asyncio import Redis

from workers.config import get_settings
from workers.consumer import Consumer, RedisQueue
from workers.db import Database
from workers.dispatch import HandlerRegistry
from workers.idempotency import EffectKeyGuard
from workers.jobs.safety import (
    SAFETY_CHECK_TOPIC,
    SAFETY_RELEASE_TOPIC,
    SafetyJobs,
)
from workers.logging import configure_logging


async def run() -> None:
    """Start one consumer loop over the configured topics."""
    settings = get_settings()
    configure_logging(settings.log_level)
    logger = logging.getLogger("workers")

    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    database = Database(settings.database_url)
    guard = EffectKeyGuard(redis, ttl_seconds=settings.effect_key_ttl_seconds)
    safety = SafetyJobs(settings=settings, database=database, guard=guard)
    registry = HandlerRegistry(
        {
            SAFETY_CHECK_TOPIC: safety.handle_check,
            SAFETY_RELEASE_TOPIC: safety.handle_release,
        }
    )
    registry.validate(settings.queues)
    consumer = Consumer(
        settings=settings,
        registry=registry,
        queue=RedisQueue(redis),
    )

    loop = asyncio.get_running_loop()
    for signum in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(signum, consumer.stop)

    logger.info("worker started", extra={"topics": settings.queues})
    try:
        await consumer.run()
    finally:
        logger.info("worker stopped")
        await database.dispose()
        await redis.aclose()


def main() -> None:
    """Run the worker process."""
    asyncio.run(run())


if __name__ == "__main__":
    main()
