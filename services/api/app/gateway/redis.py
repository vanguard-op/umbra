"""Redis client lifecycle for the gateway.

The session cache, rate-limit counters, and idempotency records all live in the
same Redis instance (architecture: Session cache). The client is created once per
process and closed during shutdown.
"""

from __future__ import annotations

from fastapi import Request
from redis.asyncio import Redis

from app.settings import Settings


def create_redis_client(settings: Settings) -> Redis:
    """Create the process Redis client, decoded to strings."""
    return Redis.from_url(
        settings.redis_url.get_secret_value(),
        encoding="utf-8",
        decode_responses=True,
        max_connections=settings.redis_max_connections,
    )


def get_redis(request: Request) -> Redis:
    """Return the process Redis client created during startup."""
    return request.app.state.redis
