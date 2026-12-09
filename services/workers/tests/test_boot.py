"""Worker boot wiring: every configured topic has a handler and one loop.

A topic without a handler fails boot instead of dropping queued jobs
(``services/workers/AGENTS.md``).
"""

from __future__ import annotations

import pytest

from workers.__main__ import build_consumers, build_registry
from workers.config import Settings
from workers.consumer import RedisQueue
from workers.db import Database
from workers.idempotency import EffectKeyGuard
from workers.jobs.analytics import ANALYTICS_INGEST_TOPIC
from workers.jobs.deletion import DELETION_PURGE_TOPIC, DELETION_SCHEDULE_TOPIC
from workers.jobs.digests import (
    DIGEST_BUILD_TOPIC,
    DIGEST_REBUILD_TOPIC,
    DIGEST_RELEASE_TOPIC,
    DIGEST_SCHEDULE_TOPIC,
)
from workers.jobs.notifications import NOTIFICATION_DELIVERY_TOPIC
from workers.jobs.safety import SAFETY_CHECK_TOPIC, SAFETY_RELEASE_TOPIC


class FakeRedis:
    async def set(self, *args: object, **kwargs: object) -> bool:
        return True

    async def get(self, key: str) -> str | None:
        return None

    async def delete(self, *keys: str) -> int:
        return 0

    async def zadd(self, key: str, mapping: dict[str, float]) -> int:
        return len(mapping)


class FakeScheduler:
    async def enqueue(
        self, topic: str, envelope: object, *, delay_seconds: float = 0.0
    ) -> None:
        return None


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "database_url": "sqlite+aiosqlite://",
        "redis_url": "redis://localhost:0/0",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def _registry(settings: Settings):
    database = Database(settings.database_url)
    redis = FakeRedis()
    return build_registry(
        settings,
        database=database,
        guard=EffectKeyGuard(redis, ttl_seconds=60),  # type: ignore[arg-type]
        scheduler=FakeScheduler(),  # type: ignore[arg-type]
    )


def test_boot_registers_every_configured_topic() -> None:
    settings = _settings()

    registry = _registry(settings)

    assert set(settings.queues) == {
        SAFETY_CHECK_TOPIC,
        SAFETY_RELEASE_TOPIC,
        NOTIFICATION_DELIVERY_TOPIC,
        ANALYTICS_INGEST_TOPIC,
        DIGEST_SCHEDULE_TOPIC,
        DIGEST_BUILD_TOPIC,
        DIGEST_REBUILD_TOPIC,
        DIGEST_RELEASE_TOPIC,
        DELETION_SCHEDULE_TOPIC,
        DELETION_PURGE_TOPIC,
    }
    for topic in settings.queues:
        assert topic in registry.topics


def test_a_configured_topic_without_a_handler_fails_boot() -> None:
    settings = _settings(worker_queues=f"{SAFETY_CHECK_TOPIC},missing.topic")

    with pytest.raises(ValueError, match=r"missing\.topic"):
        _registry(settings)


def test_boot_creates_one_consumer_per_topic() -> None:
    settings = _settings()
    registry = _registry(settings)
    queue = RedisQueue(FakeRedis())  # type: ignore[arg-type]

    consumers = build_consumers(settings, registry, queue)

    assert list(consumers) == settings.queues
    assert len({id(consumer) for consumer in consumers.values()}) == len(settings.queues)
