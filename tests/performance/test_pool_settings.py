"""Regression tests for the load-path connection pools (NFR-001).

The API engine and the seeder's Redis client are sized explicitly. These tests
pin the default the 2x run relies on and prove the pool settings reach the
engine, so a return to the SQLAlchemy default or the redis-py default fails here
instead of only under load.
"""

from __future__ import annotations

import asyncio

from tests.performance.load_harness.seed import (
    CHUNK,
    REDIS_POOL_SIZE,
    _redis_client,
    add_api_to_path,
)

add_api_to_path()

from app.gateway.redis import create_redis_client  # noqa: E402
from app.persistence.database import Database  # noqa: E402
from app.settings import Settings  # noqa: E402

POSTGRES_URL = "postgresql+asyncpg://umbra:umbra-dev@localhost:55432/umbra"


def _settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url=POSTGRES_URL,
        redis_url="redis://localhost:56379/0",
    )


def test_redis_pool_covers_a_full_seed_batch() -> None:
    assert REDIS_POOL_SIZE >= CHUNK
    client = _redis_client("redis://localhost:56379/0")
    try:
        assert client.connection_pool.max_connections == REDIS_POOL_SIZE
    finally:
        asyncio.run(client.aclose())


def test_api_pool_settings_reach_the_engine() -> None:
    settings = _settings()

    database = Database(
        settings.database_url.get_secret_value(),
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_timeout_seconds=settings.database_pool_timeout_seconds,
        pool_recycle_seconds=settings.database_pool_recycle_seconds,
    )
    pool = database.engine.pool
    assert pool.size() == settings.database_pool_size
    assert pool._max_overflow == settings.database_max_overflow

    # The default must not fall back to SQLAlchemy's 5 + 10, which a nested
    # C-005 read exhausts under the declared 2x turn concurrency.
    assert settings.database_pool_size >= 50
    assert settings.database_pool_size + settings.database_max_overflow >= 100

    asyncio.run(database.dispose())


def test_gateway_redis_pool_is_sized_for_a_2x_burst() -> None:
    settings = _settings()
    client = create_redis_client(settings)
    try:
        assert client.connection_pool.max_connections == settings.redis_max_connections
        # redis-py's default is 100; one process serving a 2x window needs more.
        assert settings.redis_max_connections > 100
    finally:
        asyncio.run(client.aclose())


def test_non_postgresql_url_keeps_its_own_pool() -> None:
    database = Database(
        "sqlite+aiosqlite://",
        pool_size=50,
        max_overflow=50,
    )

    asyncio.run(database.dispose())
