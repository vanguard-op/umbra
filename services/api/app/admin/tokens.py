"""Short-lived admin authentication records held in the session cache (NFR-013).

A staff challenge, its one-time code, and the rotating refresh credential are
operational records: they expire, are single use, and never appear in a response
beyond the value the client presents back. Keys are namespaced under
``admin:auth:`` so an owner credential can never satisfy a staff check. The
one-time code itself is issued by the identity module's code store under its own
staff namespace and is stored as a salted digest, never in plaintext.
"""

from __future__ import annotations

import hashlib
import json
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from redis.asyncio import Redis

_CHALLENGE_PREFIX = "admin:auth:challenge:"
_REFRESH_PREFIX = "admin:auth:refresh:"
_REFRESH_SESSION_PREFIX = "admin:auth:refresh-session:"

ADMIN_CODE_NAMESPACE = "admin staff sign in"
ADMIN_CODE_PURPOSE = "admin_sign_in"


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class AdminChallengeStore:
    """Single-use staff challenge identifiers bound to the submitted address."""

    def __init__(
        self,
        redis: Redis,
        ttl_seconds: int,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._redis = redis
        self._ttl_seconds = ttl_seconds
        self._clock = clock or (lambda: datetime.now(UTC))

    async def issue(self, email: str) -> tuple[str, datetime]:
        """Create one challenge and return its identifier and expiry."""
        challenge_id = secrets.token_urlsafe(32)
        expires_at = self._clock() + timedelta(seconds=self._ttl_seconds)
        await self._redis.set(
            self._key(challenge_id),
            json.dumps({"email": email.strip().lower(), "expiresAt": expires_at.isoformat()}),
            ex=self._ttl_seconds,
        )
        return challenge_id, expires_at

    async def get(self, challenge_id: str) -> str | None:
        """Return the bound address while the challenge is live."""
        key = self._key(challenge_id)
        raw = await self._redis.get(key)
        if raw is None:
            return None
        record = self._decode(raw)
        if record is None or record[1] <= self._clock():
            await self._redis.delete(key)
            return None
        return record[0]

    async def consume(self, challenge_id: str) -> str | None:
        """Read and delete a live challenge so it cannot be replayed."""
        key = self._key(challenge_id)
        raw = await self._redis.get(key)
        if raw is None:
            return None
        if not await self._redis.delete(key):
            return None
        record = self._decode(raw)
        if record is None or record[1] <= self._clock():
            return None
        return record[0]

    @staticmethod
    def _key(challenge_id: str) -> str:
        return f"{_CHALLENGE_PREFIX}{_digest(challenge_id)}"

    @staticmethod
    def _decode(raw: str) -> tuple[str, datetime] | None:
        try:
            payload = json.loads(raw)
            return str(payload["email"]), datetime.fromisoformat(payload["expiresAt"])
        except (KeyError, TypeError, ValueError):
            return None


@dataclass(frozen=True)
class AdminRefreshRecord:
    """The account and access session one admin refresh credential belongs to."""

    user_id: str
    session_id: str
    expires_at: datetime


class AdminRefreshStore:
    """Opaque, rotating refresh credentials issued only after a staff second factor."""

    def __init__(
        self,
        redis: Redis,
        ttl_days: int,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._redis = redis
        self._ttl_seconds = ttl_days * 86_400
        self._clock = clock or (lambda: datetime.now(UTC))

    async def issue(self, *, user_id: str, session_id: str) -> tuple[str, datetime]:
        """Issue one admin refresh credential for an access session."""
        token = secrets.token_urlsafe(48)
        token_digest = _digest(token)
        expires_at = self._clock() + timedelta(seconds=self._ttl_seconds)
        await self._redis.set(
            f"{_REFRESH_PREFIX}{token_digest}",
            json.dumps(
                {
                    "userId": user_id,
                    "sessionId": session_id,
                    "expiresAt": expires_at.isoformat(),
                }
            ),
            ex=self._ttl_seconds,
        )
        await self._redis.set(
            f"{_REFRESH_SESSION_PREFIX}{session_id}",
            token_digest,
            ex=self._ttl_seconds,
        )
        return token, expires_at

    async def rotate(self, token: str) -> AdminRefreshRecord | None:
        """Consume a live credential and return the session it refreshes."""
        token_digest = _digest(token)
        key = f"{_REFRESH_PREFIX}{token_digest}"
        raw = await self._redis.get(key)
        if raw is None:
            return None
        if not await self._redis.delete(key):
            # Another request rotated the credential first.
            return None
        record = self._decode(raw)
        if record is None:
            return None
        await self._redis.delete(f"{_REFRESH_SESSION_PREFIX}{record.session_id}")
        if record.expires_at <= self._clock():
            return None
        return record

    async def revoke_for_session(self, session_id: str) -> None:
        """Remove the credential issued for one access session."""
        session_key = f"{_REFRESH_SESSION_PREFIX}{session_id}"
        token_digest = await self._redis.get(session_key)
        if token_digest is None:
            return
        await self._redis.delete(f"{_REFRESH_PREFIX}{token_digest}", session_key)

    @staticmethod
    def _decode(raw: str) -> AdminRefreshRecord | None:
        try:
            payload = json.loads(raw)
            return AdminRefreshRecord(
                user_id=str(payload["userId"]),
                session_id=str(payload["sessionId"]),
                expires_at=datetime.fromisoformat(payload["expiresAt"]),
            )
        except (KeyError, TypeError, ValueError):
            return None


__all__ = [
    "ADMIN_CODE_NAMESPACE",
    "ADMIN_CODE_PURPOSE",
    "AdminChallengeStore",
    "AdminRefreshRecord",
    "AdminRefreshStore",
]
