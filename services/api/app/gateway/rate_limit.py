"""Per-principal, per-route rate limiting backed by Redis (NFR-019, C-001).

A throttled request returns the contract's typed 429 with ``Retry-After`` before it
reaches the service. The limit and window are supplied by the route module; the
specification does not set a universal budget.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from redis.asyncio import Redis

from app.errors import ProblemException
from app.gateway.principal import Principal, get_current_principal
from app.gateway.redis import get_redis

_RATE_LIMIT_PREFIX = "ratelimit:"


def rate_limit(*, limit: int, window_seconds: int, scope: str | None = None) -> Callable[..., None]:
    """Build a dependency enforcing ``limit`` requests per ``window_seconds``."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    if window_seconds < 1:
        raise ValueError("window_seconds must be at least 1")

    async def dependency(
        request: Request,
        principal: Annotated[Principal, Depends(get_current_principal)],
        redis: Annotated[Redis, Depends(get_redis)],
    ) -> None:
        route = request.scope.get("route")
        bucket = scope or getattr(route, "path", request.url.path)
        key = f"{_RATE_LIMIT_PREFIX}{bucket}:{principal.userId}"
        pipeline = redis.pipeline()
        pipeline.incr(key)
        pipeline.ttl(key)
        count, ttl = await pipeline.execute()
        if ttl < 0:
            await redis.expire(key, window_seconds)
            ttl = window_seconds
        if count > limit:
            raise ProblemException(
                status=429,
                detail="The rate limit was exceeded.",
                headers={"Retry-After": str(max(int(ttl), 1))},
            )

    return dependency
