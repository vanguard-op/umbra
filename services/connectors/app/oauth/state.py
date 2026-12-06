"""Signed, single-use OAuth state (C-006, NFR-017).

The state string carries a signed envelope: a random state id, the owner,
provider, return URL, provider redirect URI, and expiry. The PKCE verifier and
the requested scopes live in Redis under the state id and are removed by an
atomic GETDEL on first use, so a replay or a concurrent callback finds nothing.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol


class RedisStateStore(Protocol):
    """The Redis operations the state store needs."""

    async def set(self, name: str, value: str, *, ex: int | None = None, nx: bool = False): ...

    async def getdel(self, name: str) -> str | None: ...

    async def delete(self, *names: str) -> int: ...


class InvalidStateError(Exception):
    """The state is unknown, expired, edited, or already consumed."""


@dataclass(frozen=True)
class StateRecord:
    """The pending authorization details bound to one state."""

    owner_user_id: str
    provider: str
    callback_url: str
    redirect_uri: str
    code_verifier: str
    scopes: tuple[str, ...]
    expires_at: datetime


class OAuthStateStore:
    """Issue and consume signed, single-use authorization state."""

    def __init__(
        self,
        redis: RedisStateStore,
        *,
        secret: str,
        ttl_seconds: int,
        key_prefix: str = "connector:oauth:state",
    ) -> None:
        self._redis = redis
        self._secret = secret.encode("utf-8")
        self._ttl = ttl_seconds
        self._prefix = key_prefix

    async def issue(
        self,
        *,
        owner_user_id: str,
        provider: str,
        callback_url: str,
        redirect_uri: str,
        code_verifier: str,
        scopes: tuple[str, ...],
    ) -> tuple[str, datetime]:
        """Return the signed state string and its expiry."""
        state_id = secrets.token_urlsafe(32)
        expires_at = datetime.fromtimestamp(time.time() + self._ttl, tz=UTC)
        record = {
            "ownerUserId": owner_user_id,
            "provider": provider,
            "callbackUrl": callback_url,
            "redirectUri": redirect_uri,
            "codeVerifier": code_verifier,
            "scopes": list(scopes),
            "expiresAt": int(expires_at.timestamp()),
        }
        await self._redis.set(
            self._key(state_id),
            json.dumps(record, separators=(",", ":")),
            ex=self._ttl,
        )
        envelope = {
            "sid": state_id,
            "ownerUserId": owner_user_id,
            "provider": provider,
            "callbackUrl": callback_url,
            "redirectUri": redirect_uri,
            "exp": int(expires_at.timestamp()),
        }
        payload = _b64encode(
            json.dumps(envelope, separators=(",", ":"), sort_keys=True).encode("utf-8")
        )
        signature = _b64encode(
            hmac.new(self._secret, payload.encode("ascii"), hashlib.sha256).digest()
        )
        return f"{payload}.{signature}", expires_at

    async def consume(self, state: str) -> StateRecord:
        """Verify the signature and atomically remove the pending record."""
        envelope = self._verify(state)
        state_id = envelope.get("sid")
        if not isinstance(state_id, str) or not state_id:
            raise InvalidStateError("The state is not valid.")
        stored = await self._redis.getdel(self._key(state_id))
        if stored is None:
            raise InvalidStateError("The state is unknown or already used.")
        try:
            record = json.loads(stored)
            if not isinstance(record, dict):
                raise InvalidStateError("The stored state is not valid.")
            expires_at = int(record["expiresAt"])
            if expires_at <= int(time.time()):
                raise InvalidStateError("The state has expired.")
            if record.get("provider") != envelope.get("provider"):
                raise InvalidStateError("The state does not match its provider.")
            if record.get("ownerUserId") != envelope.get("ownerUserId"):
                raise InvalidStateError("The state does not match its owner.")
            scopes = record.get("scopes")
            return StateRecord(
                owner_user_id=str(record["ownerUserId"]),
                provider=str(record["provider"]),
                callback_url=str(record["callbackUrl"]),
                redirect_uri=str(record["redirectUri"]),
                code_verifier=str(record["codeVerifier"]),
                scopes=tuple(str(scope) for scope in scopes) if isinstance(scopes, list) else (),
                expires_at=datetime.fromtimestamp(expires_at, tz=UTC),
            )
        except InvalidStateError:
            raise
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise InvalidStateError("The stored state is not valid.") from exc

    def _verify(self, state: str) -> dict[str, Any]:
        try:
            payload, signature = state.split(".", 1)
        except ValueError as exc:
            raise InvalidStateError("The state is not signed.") from exc
        expected = _b64encode(
            hmac.new(self._secret, payload.encode("ascii"), hashlib.sha256).digest()
        )
        if not hmac.compare_digest(expected, signature):
            raise InvalidStateError("The state signature does not verify.")
        try:
            envelope = json.loads(_b64decode(payload))
            if not isinstance(envelope, dict):
                raise InvalidStateError("The state payload is not valid.")
            if int(envelope.get("exp", 0)) <= int(time.time()):
                raise InvalidStateError("The state has expired.")
            return envelope
        except InvalidStateError:
            raise
        except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise InvalidStateError("The state payload is not valid.") from exc

    def _key(self, state_id: str) -> str:
        return f"{self._prefix}:{state_id}"


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


__all__ = ["InvalidStateError", "OAuthStateStore", "RedisStateStore", "StateRecord"]
