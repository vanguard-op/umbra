"""Redis-backed session state and turn idempotency records.

The turn key is the contract's ``idempotencyKey``. A recorded result is returned
before any client call, so a repeated key never calls a model again. Keys and
values carry identifiers, counters, and version stamps only.
"""

from __future__ import annotations

import hashlib
from typing import Protocol

from pydantic import ValidationError

from shadow_runtime.models.turns import TurnResult
from shadow_runtime.sessions.models import STATE_VERSION, SessionState, SessionStateError

SESSION_PREFIX = "shadow:session:"
TURN_PREFIX = "shadow:turn:"


class RedisProtocol(Protocol):
    """The subset of Redis the runtime uses; a fake implements the same surface."""

    async def get(self, key: str) -> str | None: ...

    async def set(self, key: str, value: str, *, ex: int | None = None) -> object: ...

    async def delete(self, key: str) -> object: ...

    async def ping(self) -> bool: ...


def session_key(thread_id: str) -> str:
    """Return the Redis key for one thread's session."""
    return f"{SESSION_PREFIX}{thread_id}"


def turn_key(idempotency_key: str) -> str:
    """Return the Redis key for one turn's recorded result.

    The caller's key is hashed so a malformed key can never put message text in a
    Redis key; the same key still replays the same recorded result.
    """
    digest = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()
    return f"{TURN_PREFIX}{digest}"


class SessionStore:
    """Load and store sessions, and record one turn result idempotently."""

    def __init__(
        self,
        redis: RedisProtocol,
        *,
        session_ttl_seconds: int,
        idempotency_ttl_seconds: int,
    ) -> None:
        self.redis = redis
        self.session_ttl_seconds = session_ttl_seconds
        self.idempotency_ttl_seconds = idempotency_ttl_seconds

    async def load(self, thread_id: str) -> SessionState:
        """Return the stored session, or a fresh one for a new thread."""
        raw = await self.redis.get(session_key(thread_id))
        if raw is None:
            return SessionState.new(thread_id)
        try:
            state = SessionState.model_validate_json(raw)
        except ValidationError as exc:
            raise SessionStateError("The stored session state is malformed.") from exc
        if state.stateVersion != STATE_VERSION:
            raise SessionStateError("The stored session state version is not supported.")
        if state.threadId != thread_id:
            raise SessionStateError("The stored session belongs to another thread.")
        return state

    async def recorded_turn(self, idempotency_key: str) -> TurnResult | None:
        """Return the recorded result for a repeated turn key, if any."""
        raw = await self.redis.get(turn_key(idempotency_key))
        if raw is None:
            return None
        try:
            return TurnResult.model_validate_json(raw)
        except ValidationError as exc:
            raise SessionStateError("The recorded turn result is malformed.") from exc

    async def record_turn(
        self,
        *,
        idempotency_key: str,
        session: SessionState,
        result: TurnResult,
    ) -> None:
        """Store the turn result and advanced session state.

        The result is written first. If the session write fails after it, a retry
        replays the recorded result rather than calling a model again.
        """
        await self.redis.set(
            turn_key(idempotency_key),
            result.model_dump_json(exclude_none=True),
            ex=self.idempotency_ttl_seconds,
        )
        await self.redis.set(
            session_key(session.threadId),
            session.model_dump_json(),
            ex=self.session_ttl_seconds,
        )
