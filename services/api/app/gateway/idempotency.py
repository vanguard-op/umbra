"""Idempotent write support backed by Redis (C-001, FEAT-006).

A client retry or an offline replay carries ``Idempotency-Key``. The first
request claims the key and records the response; a replay with the same payload
returns that response, while reuse with a different payload is a 409. The stored
payload is the same body the client already received, never a log line.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Header, Request
from redis.asyncio import Redis

from app.errors import ProblemException

_IDEMPOTENCY_PREFIX = "idempotency:"
_MAX_KEY_LENGTH = 255


def request_fingerprint(payload: Any) -> str:
    """Hash a request payload so two retries can be compared without storing it."""
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Replay:
    """The first stored response for an idempotency key."""

    status_code: int
    body: Any
    headers: dict[str, str]


class IdempotencyStore:
    """Redis-backed claim, completion, and replay of retryable writes."""

    def __init__(self, redis: Redis, ttl_seconds: int) -> None:
        self._redis = redis
        self._ttl_seconds = ttl_seconds

    @staticmethod
    def _key(idempotency_key: str) -> str:
        return f"{_IDEMPOTENCY_PREFIX}{idempotency_key}"

    @staticmethod
    def _encode(record: dict[str, Any]) -> str:
        return json.dumps(record, separators=(",", ":"), ensure_ascii=False, default=str)

    async def begin(self, key: str, fingerprint: str) -> Replay | None:
        """Claim a key or return the stored response for a matching replay."""
        cache_key = self._key(key)
        raw: str | None = None
        for _ in range(2):
            claimed = await self._redis.set(
                cache_key,
                self._encode({"fingerprint": fingerprint, "state": "in_progress"}),
                nx=True,
                ex=self._ttl_seconds,
            )
            if claimed:
                return None
            raw = await self._redis.get(cache_key)
            if raw is not None:
                break
        if raw is None:
            # The key disappeared between SET NX and GET; treat it as a conflict
            # rather than performing the side effect twice.
            raise ProblemException(
                status=409,
                detail="The request could not be claimed for idempotent execution.",
            )
        try:
            record = json.loads(raw)
        except (TypeError, ValueError) as exc:
            raise ProblemException(
                status=409,
                detail="The idempotency record for this request is not readable.",
            ) from exc
        if record.get("fingerprint") != fingerprint:
            raise ProblemException(
                status=409,
                detail="This Idempotency-Key was already used with a different request.",
            )
        if record.get("state") != "complete":
            raise ProblemException(
                status=409,
                detail="A request with this Idempotency-Key is still being processed.",
            )
        return Replay(
            status_code=int(record["statusCode"]),
            body=record["body"],
            headers={str(k): str(v) for k, v in record.get("headers", {}).items()},
        )

    async def complete(
        self,
        key: str,
        fingerprint: str,
        *,
        status_code: int,
        body: Any,
        headers: dict[str, str] | None = None,
    ) -> None:
        """Store the first response so a later retry replays it."""
        await self._redis.set(
            self._key(key),
            self._encode(
                {
                    "fingerprint": fingerprint,
                    "state": "complete",
                    "statusCode": status_code,
                    "body": body,
                    "headers": headers or {},
                }
            ),
            ex=self._ttl_seconds,
        )

    async def abort(self, key: str, fingerprint: str) -> None:
        """Release a claim after a failed attempt so the client may retry."""
        cache_key = self._key(key)
        raw = await self._redis.get(cache_key)
        if raw is None:
            return
        try:
            record = json.loads(raw)
        except (TypeError, ValueError):
            return
        if record.get("fingerprint") == fingerprint and record.get("state") == "in_progress":
            await self._redis.delete(cache_key)


def get_idempotency_store(request: Request) -> IdempotencyStore:
    """Return the process idempotency store created during startup."""
    store = getattr(request.app.state, "idempotency", None)
    if store is None:
        raise ProblemException(
            status=503,
            detail="Idempotent write handling is temporarily unavailable.",
        )
    return store


async def require_idempotency_key(
    idempotency_key: Annotated[
        str,
        Header(alias="Idempotency-Key", min_length=1, max_length=_MAX_KEY_LENGTH),
    ],
) -> str:
    """Validate and return the header the contract requires on retryable writes."""
    return idempotency_key
