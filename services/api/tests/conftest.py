"""Shared test configuration for the API.

The environment is populated before the application module is imported so settings
validation has the non-secret test values it needs. No test opens a network
connection: the database handle and Redis are replaced by test doubles, and the
gateway helpers read them through the application state.
"""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Iterator
from pathlib import Path

# The workspace-wide pytest invocation runs from the repository root, where
# services/api is not on sys.path. Make `import app` resolve for both invocations.
_API_ROOT = Path(__file__).resolve().parents[1]
if str(_API_ROOT) not in sys.path:
    sys.path.insert(0, str(_API_ROOT))

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://umbra:umbra-dev@localhost:5432/umbra",
)
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("BUILD_VERSION", "test-build")
os.environ.setdefault("ENVIRONMENT", "test")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from redis.exceptions import RedisError  # noqa: E402

from app.gateway.dependencies import get_database  # noqa: E402
from app.gateway.idempotency import IdempotencyStore  # noqa: E402
from app.gateway.principal import SessionStore  # noqa: E402
from app.gateway.redis import get_redis  # noqa: E402
from app.main import create_app  # noqa: E402
from app.settings import Settings  # noqa: E402


class FakeDatabase:
    """Database stand-in that answers the health probe without a socket."""

    def __init__(self, reachable: bool) -> None:
        self.reachable = reachable

    async def ping(self) -> bool:
        return self.reachable


class FakeRedis:
    """In-memory Redis double for sessions, rate limits, idempotency, and queues."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.expiries: dict[str, float] = {}
        self.sorted: dict[str, dict[str, float]] = {}
        self.fail_zadd = False

    def _purge(self, key: str) -> None:
        deadline = self.expiries.get(key)
        if deadline is not None and deadline <= time.monotonic():
            self.values.pop(key, None)
            self.expiries.pop(key, None)

    async def get(self, key: str) -> str | None:
        self._purge(key)
        return self.values.get(key)

    async def set(
        self,
        key: str,
        value: str,
        *,
        ex: int | None = None,
        nx: bool = False,
        keepttl: bool = False,
    ) -> bool | None:
        self._purge(key)
        if nx and key in self.values:
            return None
        self.values[key] = value
        if ex is not None:
            self.expiries[key] = time.monotonic() + ex
        elif not keepttl:
            self.expiries.pop(key, None)
        return True

    async def delete(self, *keys: str) -> int:
        removed = 0
        for key in keys:
            if key in self.values:
                removed += 1
            self.values.pop(key, None)
            self.expiries.pop(key, None)
        return removed

    async def expire(self, key: str, seconds: int) -> bool:
        self._purge(key)
        if key not in self.values:
            return False
        self.expiries[key] = time.monotonic() + seconds
        return True

    async def ttl(self, key: str) -> int:
        self._purge(key)
        if key not in self.values:
            return -2
        deadline = self.expiries.get(key)
        if deadline is None:
            return -1
        return max(int(deadline - time.monotonic()), 0)

    async def incr(self, key: str) -> int:
        self._purge(key)
        value = int(self.values.get(key, "0")) + 1
        self.values[key] = str(value)
        return value

    async def zadd(self, key: str, mapping: dict[str, float]) -> int:
        if self.fail_zadd:
            raise RedisError("queue unavailable")
        bucket = self.sorted.setdefault(key, {})
        added = 0
        for member, score in mapping.items():
            if member not in bucket:
                added += 1
            bucket[member] = float(score)
        return added

    async def zcard(self, key: str) -> int:
        return len(self.sorted.get(key, {}))

    def pipeline(self) -> FakePipeline:
        return FakePipeline(self)

    async def aclose(self) -> None:
        return None


class FakePipeline:
    """Minimal pipeline for the rate-limit counter."""

    def __init__(self, redis: FakeRedis) -> None:
        self._redis = redis
        self._operations: list[tuple[str, str]] = []

    def incr(self, key: str) -> FakePipeline:
        self._operations.append(("incr", key))
        return self

    def ttl(self, key: str) -> FakePipeline:
        self._operations.append(("ttl", key))
        return self

    async def execute(self) -> list[int]:
        results: list[int] = []
        for operation, key in self._operations:
            results.append(await getattr(self._redis, operation)(key))
        return results


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None)


@pytest.fixture
def fake_redis() -> FakeRedis:
    return FakeRedis()


@pytest.fixture
def client(settings: Settings, fake_redis: FakeRedis) -> Iterator[TestClient]:
    yield from _client_factory(settings, fake_redis, reachable=True)


@pytest.fixture
def degraded_client(settings: Settings, fake_redis: FakeRedis) -> Iterator[TestClient]:
    yield from _client_factory(settings, fake_redis, reachable=False)


def _client_factory(
    settings: Settings,
    fake_redis: FakeRedis,
    *,
    reachable: bool,
) -> Iterator[TestClient]:
    app = create_app(settings)
    app.state.redis = fake_redis
    app.state.sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    app.state.idempotency = IdempotencyStore(fake_redis, settings.idempotency_ttl_seconds)
    app.dependency_overrides[get_database] = lambda: FakeDatabase(reachable)
    app.dependency_overrides[get_redis] = lambda: fake_redis
    client = TestClient(app)
    try:
        yield client
    finally:
        client.close()
