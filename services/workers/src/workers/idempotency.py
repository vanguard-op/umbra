"""Effect-key guard: the one place duplicate suppression is decided.

A handler claims its effect key in Redis with ``SET NX`` and an expiry before its
first write. A claimed key means this attempt owns the effect; a duplicate claim
returns the recorded result and the job is acknowledged. The database rows the
handler writes carry the same invariant under a unique constraint, so a lost
claim still cannot write twice.
"""

from __future__ import annotations

from dataclasses import dataclass

from redis.asyncio import Redis

_PENDING = "pending"
_PREFIX = "worker:effect:"


@dataclass(frozen=True, slots=True)
class Claim:
    """The outcome of claiming one effect key."""

    acquired: bool
    result: str | None = None

    @property
    def duplicate(self) -> bool:
        return not self.acquired


class EffectKeyGuard:
    """Claim, complete, and read back effect keys in Redis."""

    def __init__(self, redis: Redis, *, ttl_seconds: int) -> None:
        if ttl_seconds < 1:
            raise ValueError("ttl_seconds must be positive")
        self._redis = redis
        self._ttl = ttl_seconds

    def _key(self, effect_key: str) -> str:
        return f"{_PREFIX}{effect_key}"

    async def claim(self, effect_key: str) -> Claim:
        """Claim ``effect_key`` or return the duplicate's stored state."""
        key = self._key(effect_key)
        claimed = await self._redis.set(key, _PENDING, ex=self._ttl, nx=True)
        if claimed:
            return Claim(acquired=True)
        return Claim(acquired=False, result=await self._redis.get(key))

    async def complete(self, effect_key: str, result: str = "done") -> None:
        """Record the effect's outcome for later duplicate reads."""
        await self._redis.set(self._key(effect_key), result, ex=self._ttl)

    async def release(self, effect_key: str) -> None:
        """Drop a still-pending claim so a retry may re-drive the effect.

        A completed claim is left in place: the duplicate path must keep
        returning the recorded result. Releasing on a transient failure lets the
        retry reclassify while the unique constraint keeps the writes single.
        """
        key = self._key(effect_key)
        if await self._redis.get(key) == _PENDING:
            await self._redis.delete(key)


__all__ = ["Claim", "EffectKeyGuard"]
