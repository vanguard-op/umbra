"""Principal resolution, bearer sessions, and role claims (C-001, NFR-019).

The gateway resolves the bearer credential once per request from the server-side
session cache, so a sign-out or consent withdrawal revokes access immediately
instead of waiting for a token to expire. A route that needs a role depends on
``require_roles``; no payload field grants access.
"""

from __future__ import annotations

import hashlib
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, ValidationError
from redis.asyncio import Redis

from app.errors import ProblemException
from app.persistence.models.enums import UserRole

_SESSION_KEY_PREFIX = "session:"
_STAFF_ROLES = frozenset(
    {UserRole.SUPPORT, UserRole.TRUST_SAFETY, UserRole.TRUST_SAFETY_LEAD}
)

bearer_scheme = HTTPBearer(auto_error=False)


class Principal(BaseModel):
    """The authenticated actor and the claims resolved for one request."""

    model_config = ConfigDict(extra="forbid")

    userId: str
    sessionId: str
    role: UserRole
    secondFactor: bool
    expiresAt: datetime
    region: str | None = None


def _session_key(token: str) -> str:
    # The plaintext bearer token is never stored; only its digest is the cache key.
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return f"{_SESSION_KEY_PREFIX}{digest}"


class SessionStore:
    """Server-side bearer sessions held in Redis (architecture: Session cache)."""

    def __init__(self, redis: Redis, ttl_seconds: int) -> None:
        self._redis = redis
        self._ttl_seconds = ttl_seconds

    async def create(
        self,
        *,
        user_id: str,
        role: UserRole,
        second_factor: bool = False,
        region: str | None = None,
    ) -> tuple[str, Principal]:
        """Issue one access token and persist its session record."""
        token = secrets.token_urlsafe(32)
        now = datetime.now(UTC)
        principal = Principal(
            userId=user_id,
            sessionId=str(uuid4()),
            role=role,
            secondFactor=second_factor,
            expiresAt=now + timedelta(seconds=self._ttl_seconds),
            region=region,
        )
        await self._redis.set(
            _session_key(token),
            principal.model_dump_json(),
            ex=self._ttl_seconds,
        )
        return token, principal

    async def resolve(self, token: str) -> Principal | None:
        """Return the principal for a live token, or ``None`` when it is not valid."""
        raw = await self._redis.get(_session_key(token))
        if raw is None:
            return None
        try:
            principal = Principal.model_validate_json(raw)
        except ValidationError:
            # A corrupt record is treated as an invalid session, never trusted.
            return None
        if principal.expiresAt <= datetime.now(UTC):
            await self.revoke(token)
            return None
        return principal

    async def revoke(self, token: str) -> None:
        """Remove one session so the token stops working on the next request."""
        await self._redis.delete(_session_key(token))


def get_session_store(request: Request) -> SessionStore:
    """Return the process session store created during startup."""
    store = getattr(request.app.state, "sessions", None)
    if store is None:
        raise ProblemException(
            status=503,
            detail="Authentication is temporarily unavailable.",
        )
    return store


async def get_current_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    sessions: Annotated[SessionStore, Depends(get_session_store)],
) -> Principal:
    """Resolve the bearer credential or reject the request before routing."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ProblemException(status=401, detail="Authentication is required.")
    principal = await sessions.resolve(credentials.credentials)
    if principal is None:
        raise ProblemException(
            status=401,
            detail="The access token is missing, expired, or invalid.",
        )
    request.state.principal = principal
    return principal


def require_roles(*roles: UserRole) -> Callable[..., Principal]:
    """Build a dependency that allows only the named roles (C-001, C-002)."""

    async def dependency(
        principal: Annotated[Principal, Depends(get_current_principal)],
    ) -> Principal:
        if principal.role not in roles:
            raise ProblemException(
                status=403,
                detail="The caller is not allowed to perform this operation.",
            )
        return principal

    return dependency


async def require_second_factor(
    principal: Annotated[Principal, Depends(get_current_principal)],
) -> Principal:
    """Reject a staff session that has not completed its second factor (NFR-013)."""
    if not principal.secondFactor:
        raise ProblemException(
            status=403,
            detail="A second factor is required for this operation.",
        )
    return principal


async def require_staff(
    principal: Annotated[Principal, Depends(get_current_principal)],
) -> Principal:
    """Allow only staff roles that completed the second factor (C-002)."""
    if principal.role not in _STAFF_ROLES:
        raise ProblemException(
            status=403,
            detail="The caller is not allowed to perform this operation.",
        )
    if not principal.secondFactor:
        raise ProblemException(
            status=403,
            detail="A second factor is required for this operation.",
        )
    return principal


def is_staff_role(role: UserRole | str) -> bool:
    """Return whether a role belongs to the Trust and Safety console."""
    try:
        return UserRole(role) in _STAFF_ROLES
    except ValueError:
        return False


# Re-exported for route modules that need to build their own role dependency.
__all__ = [
    "Principal",
    "SessionStore",
    "get_current_principal",
    "get_session_store",
    "is_staff_role",
    "require_roles",
    "require_second_factor",
    "require_staff",
]
