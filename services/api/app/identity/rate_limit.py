"""Per-address throttling for the public authentication routes (C-001).

The gateway's rate limiter keys on a resolved principal, which a visitor at the
age gate or sign-in screen does not have yet. These routes are counted by client
address before any account lookup, so a throttled request never reaches the
service.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from redis.asyncio import Redis

from app.errors import ProblemException
from app.gateway.redis import get_redis

_PREFIX = "ratelimit:public:"


def public_rate_limit(
    scope: str, *, limit: int, window_seconds: int
) -> Callable[..., None]:
    """Build a dependency allowing ``limit`` requests per address per window."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    if window_seconds < 1:
        raise ValueError("window_seconds must be at least 1")

    async def dependency(
        request: Request,
        redis: Annotated[Redis, Depends(get_redis)],
    ) -> None:
        address = request.client.host if request.client else "unknown"
        key = f"{_PREFIX}{scope}:{address}"
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window_seconds)
        if count > limit:
            ttl = await redis.ttl(key)
            raise ProblemException(
                status=429,
                detail="The rate limit was exceeded.",
                headers={"Retry-After": str(max(int(ttl), 1))},
            )

    return dependency
