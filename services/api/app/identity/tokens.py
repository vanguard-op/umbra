"""Short-lived authentication records held in the session cache (NFR-019).

Age-attestation tokens, one-time email codes, refresh credentials, and their
lookup indexes are operational records, not schema entities: they expire, are
single use, and never appear in a response beyond the value the client presents
back. One-time codes are stored as a salted scrypt digest so a cache dump does not
yield a usable code.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from redis.asyncio import Redis

_ATTESTATION_PREFIX = "auth:attestation:"
_EMAIL_CODE_PREFIX = "auth:email-code:"
_REFRESH_PREFIX = "auth:refresh:"
_REFRESH_USER_PREFIX = "auth:refresh-user:"
_REFRESH_SESSION_PREFIX = "auth:refresh-session:"

_CODE_DIGITS = 6
_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _expires_at(now: datetime, seconds: int) -> datetime:
    return now + timedelta(seconds=seconds)


class AttestationStore:
    """Single-use adult-attestation tokens that registration consumes."""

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

    async def issue(self) -> tuple[str, datetime]:
        token = secrets.token_urlsafe(32)
        now = self._clock()
        expires_at = _expires_at(now, self._ttl_seconds)
        await self._redis.set(
            f"{_ATTESTATION_PREFIX}{_digest(token)}",
            json.dumps({"expiresAt": expires_at.isoformat()}),
            ex=self._ttl_seconds,
        )
        return token, expires_at

    async def consume(self, token: str) -> bool:
        """Return whether the token was live; a live token is deleted as it is read."""
        key = f"{_ATTESTATION_PREFIX}{_digest(token)}"
        raw = await self._redis.get(key)
        if raw is None:
            return False
        if not await self._redis.delete(key):
            # Another request consumed the token between the read and the delete.
            return False
        try:
            record = json.loads(raw)
            expires_at = datetime.fromisoformat(record["expiresAt"])
        except (KeyError, TypeError, ValueError):
            return False
        return expires_at > self._clock()


def _code_key(email: str) -> str:
    return f"{_EMAIL_CODE_PREFIX}{email.strip().lower()}"


def _scrypt(code: str, salt: bytes) -> bytes:
    return hashlib.scrypt(code.encode("utf-8"), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P)


@dataclass(frozen=True)
class EmailCodeRecord:
    salt: bytes
    digest: bytes
    attempts: int
    purpose: str


class EmailCodeStore:
    """Six-digit one-time codes for the sign-in and registration fallback."""

    def __init__(
        self,
        redis: Redis,
        *,
        ttl_seconds: int,
        max_attempts: int,
    ) -> None:
        self._redis = redis
        self._ttl_seconds = ttl_seconds
        self._max_attempts = max_attempts

    async def issue(self, email: str, purpose: str) -> str:
        code = f"{secrets.randbelow(10**_CODE_DIGITS):0{_CODE_DIGITS}d}"
        salt = secrets.token_bytes(16)
        record = {
            "salt": salt.hex(),
            "digest": _scrypt(code, salt).hex(),
            "attempts": 0,
            "purpose": purpose,
        }
        await self._redis.set(
            _code_key(email),
            json.dumps(record),
            ex=self._ttl_seconds,
        )
        return code

    async def consume(self, email: str, code: str) -> str | None:
        """Return the code's purpose on success; a wrong guess is counted."""
        key = _code_key(email)
        raw = await self._redis.get(key)
        if raw is None:
            return None
        try:
            payload = json.loads(raw)
            record = EmailCodeRecord(
                salt=bytes.fromhex(payload["salt"]),
                digest=bytes.fromhex(payload["digest"]),
                attempts=int(payload["attempts"]),
                purpose=str(payload["purpose"]),
            )
        except (KeyError, TypeError, ValueError):
            await self._redis.delete(key)
            return None

        if hmac.compare_digest(_scrypt(code, record.salt), record.digest):
            if not await self._redis.delete(key):
                return None
            return record.purpose

        attempts = record.attempts + 1
        if attempts >= self._max_attempts:
            await self._redis.delete(key)
        else:
            await self._redis.set(
                key,
                json.dumps(
                    {
                        "salt": record.salt.hex(),
                        "digest": record.digest.hex(),
                        "attempts": attempts,
                        "purpose": record.purpose,
                    }
                ),
                keepttl=True,
            )
        return None


@dataclass(frozen=True)
class RefreshRecord:
    user_id: str
    session_id: str
    expires_at: datetime


class RefreshTokenStore:
    """Opaque, rotating refresh credentials tied to one access session."""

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
        token = secrets.token_urlsafe(48)
        token_digest = _digest(token)
        expires_at = _expires_at(self._clock(), self._ttl_seconds)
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
            f"{_REFRESH_SESSION_PREFIX}{session_id}", token_digest, ex=self._ttl_seconds
        )
        await self._append_user(self._user_key(user_id), token_digest)
        return token, expires_at

    async def rotate(self, token: str) -> RefreshRecord | None:
        """Return the record for a live token and consume it for a single use."""
        token_digest = _digest(token)
        key = f"{_REFRESH_PREFIX}{token_digest}"
        raw = await self._redis.get(key)
        if raw is None:
            return None
        record = self._decode(raw)
        if not await self._redis.delete(key):
            # Another request rotated the credential first.
            return None
        if record is None:
            return None
        await self._redis.delete(f"{_REFRESH_SESSION_PREFIX}{record.session_id}")
        await self._remove_user(self._user_key(record.user_id), token_digest)
        if record.expires_at <= self._clock():
            return None
        return record

    async def revoke_for_session(self, session_id: str) -> None:
        """Revoke the refresh credential issued for one access session."""
        session_key = f"{_REFRESH_SESSION_PREFIX}{session_id}"
        token_digest = await self._redis.get(session_key)
        if token_digest is None:
            return
        key = f"{_REFRESH_PREFIX}{token_digest}"
        raw = await self._redis.get(key)
        record = self._decode(raw) if raw is not None else None
        await self._redis.delete(key, session_key)
        if record is not None:
            await self._remove_user(self._user_key(record.user_id), token_digest)

    async def revoke_all_for_user(self, user_id: str) -> None:
        """Revoke every refresh credential held for an account (NFR-019 withdrawal)."""
        user_key = self._user_key(user_id)
        raw = await self._redis.get(user_key)
        digests = self._decode_list(raw)
        for token_digest in digests:
            key = f"{_REFRESH_PREFIX}{token_digest}"
            record_raw = await self._redis.get(key)
            record = self._decode(record_raw) if record_raw is not None else None
            await self._redis.delete(key)
            if record is not None:
                await self._redis.delete(f"{_REFRESH_SESSION_PREFIX}{record.session_id}")
        await self._redis.delete(user_key)

    @staticmethod
    def _user_key(user_id: str) -> str:
        return f"{_REFRESH_USER_PREFIX}{user_id}"

    @staticmethod
    def _decode(raw: str) -> RefreshRecord | None:
        try:
            payload = json.loads(raw)
            return RefreshRecord(
                user_id=str(payload["userId"]),
                session_id=str(payload["sessionId"]),
                expires_at=datetime.fromisoformat(payload["expiresAt"]),
            )
        except (KeyError, TypeError, ValueError):
            return None

    @staticmethod
    def _decode_list(raw: str | None) -> list[str]:
        if raw is None:
            return []
        try:
            payload = json.loads(raw)
        except (TypeError, ValueError):
            return []
        return [str(item) for item in payload] if isinstance(payload, list) else []

    async def _append_user(self, user_key: str, token_digest: str) -> None:
        digests = self._decode_list(await self._redis.get(user_key))
        digests.append(token_digest)
        await self._redis.set(user_key, json.dumps(digests), ex=self._ttl_seconds)

    async def _remove_user(self, user_key: str, token_digest: str) -> None:
        current = self._decode_list(await self._redis.get(user_key))
        digests = [item for item in current if item != token_digest]
        if digests:
            await self._redis.set(user_key, json.dumps(digests), keepttl=True)
        else:
            await self._redis.delete(user_key)
