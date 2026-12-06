"""Redis idempotency reservations for execution and undo (C-006, FEAT-006).

The key is reserved before the first provider call and the typed outcome is
recorded under it. A duplicate request replays the recorded outcome, a
concurrent duplicate is told the execution is in progress, and neither issues a
second external call. When Redis cannot answer the reservation the call is
refused rather than run unkeyed (services/connectors/AGENTS.md).
"""

from __future__ import annotations

import enum
import json
import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger("app.actions.idempotency")

# The platform's idempotency replay window (`.env.example` IDEMPOTENCY_TTL_SECONDS).
# The connector retains the recorded outcome at least as long as the caller that
# derived the key, so a late retry still replays instead of calling again.
DEFAULT_TTL_SECONDS = 86_400

_PREFIX = "connector:idempotency"
_IN_PROGRESS = "in_progress"
_COMPLETE = "complete"


class ReservationState(enum.StrEnum):
    """What a reservation attempt found under the key."""

    RESERVED = "reserved"
    REPLAYED = "replayed"
    IN_PROGRESS = "in_progress"


class IdempotencyUnavailable(Exception):
    """The reservation store could not answer, so the call must be refused."""


@dataclass(frozen=True)
class Reservation:
    """The result of reserving one idempotency key."""

    state: ReservationState
    outcome: dict[str, Any] | None = None


class IdempotencyStore:
    """Redis-backed reservation, replay, and record of connector operations."""

    def __init__(
        self,
        redis,
        *,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
        prefix: str = _PREFIX,
    ) -> None:
        self._redis = redis
        self._ttl = ttl_seconds
        self._prefix = prefix

    def _key(self, operation: str, key: str) -> str:
        # Execution and undo derive their keys from the same action; the
        # operation segment keeps the two outcomes from colliding.
        return f"{self._prefix}:{operation}:{key}"

    async def reserve(self, *, operation: str, key: str) -> Reservation:
        """Claim the key, or return the recorded outcome or in-progress state.

        Raises IdempotencyUnavailable when Redis cannot be reached or answers
        with an unreadable record; the caller must refuse rather than call the
        provider without a reservation.
        """
        name = self._key(operation, key)
        marker = _encode({"state": _IN_PROGRESS})
        for _ in range(2):
            try:
                claimed = await self._redis.set(name, marker, ex=self._ttl, nx=True)
            except Exception as exc:
                raise IdempotencyUnavailable(
                    "The idempotency store could not reserve the key."
                ) from exc
            if claimed:
                return Reservation(state=ReservationState.RESERVED)
            try:
                raw = await self._redis.get(name)
            except Exception as exc:
                raise IdempotencyUnavailable(
                    "The idempotency store could not read the key."
                ) from exc
            if raw is None:
                # The record expired between SET NX and GET; try the claim once
                # more rather than calling the provider unkeyed.
                continue
            record = _decode(raw)
            if record is None:
                raise IdempotencyUnavailable(
                    "The idempotency record for this key is not readable."
                )
            if record.get("state") == _COMPLETE:
                outcome = record.get("outcome")
                if not isinstance(outcome, dict):
                    raise IdempotencyUnavailable(
                        "The idempotency record for this key is not readable."
                    )
                return Reservation(state=ReservationState.REPLAYED, outcome=outcome)
            return Reservation(state=ReservationState.IN_PROGRESS)
        raise IdempotencyUnavailable("The idempotency key could not be reserved.")

    async def record(
        self, *, operation: str, key: str, outcome: dict[str, Any]
    ) -> bool:
        """Store the typed outcome under the key; a later retry replays it.

        This runs after the provider call, so a failure here cannot unwind the
        external change. It is logged as an error and reported to the caller.
        """
        payload = _encode({"state": _COMPLETE, "outcome": outcome})
        try:
            await self._redis.set(self._key(operation, key), payload, ex=self._ttl)
        except Exception:
            logger.error("idempotency outcome could not be recorded")
            return False
        return True

    async def release(self, *, operation: str, key: str) -> None:
        """Release a reservation whose provider call never happened."""
        try:
            await self._redis.delete(self._key(operation, key))
        except Exception:
            logger.warning("idempotency reservation could not be released")


def _encode(record: dict[str, Any]) -> str:
    return json.dumps(record, separators=(",", ":"), ensure_ascii=False, default=str)


def _decode(raw: Any) -> dict[str, Any] | None:
    if isinstance(raw, bytes):
        try:
            raw = raw.decode("utf-8")
        except UnicodeDecodeError:
            return None
    if not isinstance(raw, str):
        return None
    try:
        record = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return record if isinstance(record, dict) else None


__all__ = [
    "DEFAULT_TTL_SECONDS",
    "IdempotencyStore",
    "IdempotencyUnavailable",
    "Reservation",
    "ReservationState",
]