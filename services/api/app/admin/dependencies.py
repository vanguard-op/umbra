"""Composition for the admin routes.

The router depends on a service, never on a session or a store, so the HTTP layer
holds no transaction and a test can replace the service at the boundary. Public
staff-auth routes are throttled by address in the router; every case operation
requires a staff role and the second-factor claim the gateway resolves.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from redis.asyncio import Redis

from app.admin.auth import AdminAuthService
from app.admin.service import AdminCaseService
from app.admin.tokens import AdminChallengeStore, AdminRefreshStore
from app.conversations.safety_jobs import RedisSafetyJobQueue, SafetyJobQueue
from app.errors import ProblemException
from app.gateway.dependencies import get_app_settings, get_database, get_redis
from app.gateway.principal import Principal, get_current_principal, get_session_store
from app.identity.config import get_identity_settings
from app.identity.email import SmtpEmailSender
from app.identity.tokens import EmailCodeStore
from app.persistence.database import Database
from app.persistence.models.enums import UserRole

_CASE_ROLES = frozenset(
    {UserRole.SUPPORT, UserRole.TRUST_SAFETY, UserRole.TRUST_SAFETY_LEAD}
)
_ENFORCER_ROLES = frozenset({UserRole.TRUST_SAFETY, UserRole.TRUST_SAFETY_LEAD})
_DENIED = "The caller is not allowed to perform this operation."


async def require_case_reader(
    principal: Annotated[Principal, Depends(get_current_principal)],
) -> Principal:
    """Allow a second-factor session for any staff role that can read a case."""
    if principal.role not in _CASE_ROLES or not principal.secondFactor:
        raise ProblemException(status=403, detail=_DENIED)
    return principal


async def require_enforcer(
    principal: Annotated[Principal, Depends(get_current_principal)],
) -> Principal:
    """Allow only Trust and Safety roles that may enforce on a case."""
    if principal.role not in _ENFORCER_ROLES or not principal.secondFactor:
        raise ProblemException(status=403, detail=_DENIED)
    return principal



async def get_admin_auth_service(
    request: Request,
    database: Annotated[Database, Depends(get_database)],
    redis: Annotated[Redis, Depends(get_redis)],
) -> AdminAuthService:
    """Build the staff-auth service around the process cache and one database."""
    settings = get_app_settings(request)
    identity_settings = get_identity_settings()
    return AdminAuthService(
        database=database,
        challenges=AdminChallengeStore(
            redis, ttl_seconds=identity_settings.challenge_ttl_seconds
        ),
        email_codes=EmailCodeStore(
            redis,
            ttl_seconds=identity_settings.email_code_ttl_seconds,
            max_attempts=identity_settings.email_code_max_attempts,
        ),
        refresh_tokens=AdminRefreshStore(redis, settings.refresh_token_ttl_days),
        sessions=get_session_store(request),
        email_sender=SmtpEmailSender.from_settings(identity_settings),
        access_token_ttl_seconds=settings.access_token_ttl_seconds,
        email_code_ttl_seconds=identity_settings.email_code_ttl_seconds,
    )


def get_safety_jobs(
    request: Request, redis: Annotated[Redis, Depends(get_redis)]
) -> SafetyJobQueue:
    """Return the injected safety queue or publish on the process Redis."""
    injected = getattr(request.app.state, "safety_jobs", None)
    if injected is not None:
        return injected
    return RedisSafetyJobQueue(redis)


def get_admin_case_service(
    database: Annotated[Database, Depends(get_database)],
    safety: Annotated[SafetyJobQueue, Depends(get_safety_jobs)],
) -> AdminCaseService:
    """Build the case service around the process database and safety queue."""
    return AdminCaseService(database=database, safety=safety)


AdminAuthServiceDep = Annotated[AdminAuthService, Depends(get_admin_auth_service)]
AdminCaseServiceDep = Annotated[AdminCaseService, Depends(get_admin_case_service)]


__all__ = [
    "AdminAuthServiceDep",
    "AdminCaseServiceDep",
    "get_admin_auth_service",
    "get_admin_case_service",
    "require_case_reader",
    "require_enforcer",
]
