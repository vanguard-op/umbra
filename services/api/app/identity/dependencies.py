"""Composition for the identity routes.

Routers depend on the service, never on a session or a store, so the HTTP layer
holds no transaction and the tests can replace the whole service at the boundary.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials
from redis.asyncio import Redis

from app.errors import ProblemException
from app.gateway.dependencies import (
    get_app_settings,
    get_current_principal,
    get_database,
    get_session_store,
)
from app.gateway.principal import Principal, SessionStore, bearer_scheme
from app.gateway.redis import get_redis
from app.identity.config import get_identity_settings
from app.identity.deletion import SqlAccountRecords
from app.identity.email import SmtpEmailSender
from app.identity.passkeys import WebAuthnPasskeyService
from app.identity.repository import IdentityStores, SqlPasskeyStore, SqlUserStore
from app.identity.service import IdentityService
from app.identity.storage import S3PhotoStore
from app.identity.tokens import AttestationStore, EmailCodeStore, RefreshTokenStore
from app.persistence.database import Database
from app.policy.service import PolicyService
from app.shadows.repository import SqlShadowStore
from app.shadows.service import ShadowService
from app.telemetry.events import AnalyticsEmitter
from app.telemetry.jobs import RedisJobQueue


async def get_identity_service(
    request: Request,
    database: Annotated[Database, Depends(get_database)],
    redis: Annotated[Redis, Depends(get_redis)],
) -> AsyncIterator[IdentityService]:
    """Build the identity service around one request-scoped session."""
    settings = get_app_settings(request)
    identity_settings = get_identity_settings()

    async with database.session() as session:
        shadow_service = ShadowService(
            shadows=SqlShadowStore(session),
            model_version=identity_settings.shadow_model_version,
            commit=session.commit,
        )
        passkeys = WebAuthnPasskeyService(
            redis,
            rp_id=identity_settings.webauthn_rp_id,
            rp_name=identity_settings.webauthn_rp_name,
            allowed_origins=identity_settings.allowed_origins,
            challenge_ttl_seconds=identity_settings.challenge_ttl_seconds,
            directory=SqlPasskeyStore(session),
        )
        service = IdentityService(
            stores=IdentityStores(
                users=SqlUserStore(session),
                passkeys=SqlPasskeyStore(session),
            ),
            shadows=shadow_service,
            policy=PolicyService.for_session(session),
            passkeys=passkeys,
            attestations=AttestationStore(redis, identity_settings.attestation_ttl_seconds),
            email_codes=EmailCodeStore(
                redis,
                ttl_seconds=identity_settings.email_code_ttl_seconds,
                max_attempts=identity_settings.email_code_max_attempts,
            ),
            refresh_tokens=RefreshTokenStore(redis, settings.refresh_token_ttl_days),
            sessions=request.app.state.sessions,
            analytics=AnalyticsEmitter(
                RedisJobQueue(redis), app_version=settings.build_version
            ),
            email_sender=SmtpEmailSender.from_settings(identity_settings),
            photos=S3PhotoStore.from_settings(identity_settings),
            commit=session.commit,
            access_token_ttl_seconds=settings.access_token_ttl_seconds,
            email_code_ttl_seconds=identity_settings.email_code_ttl_seconds,
            account_records=SqlAccountRecords(session),
        )
        yield service


IdentityServiceDep = Annotated[IdentityService, Depends(get_identity_service)]


async def get_optional_principal(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
    sessions: Annotated[SessionStore, Depends(get_session_store)],
) -> Principal | None:
    """Resolve a bearer token when present without making the route private.

    Age Attestation serves an anonymous visitor and a signed-in pending account
    (FEAT-001, Screen 2). A malformed or expired token is still rejected rather
    than silently ignored.
    """
    if credentials is None:
        return None
    if credentials.scheme.lower() != "bearer":
        raise ProblemException(status=401, detail="Authentication is required.")
    principal = await sessions.resolve(credentials.credentials)
    if principal is None:
        raise ProblemException(
            status=401,
            detail="The access token is missing, expired, or invalid.",
        )
    return principal


OptionalPrincipalDep = Annotated[Principal | None, Depends(get_optional_principal)]


async def require_active_account(
    principal: Annotated[Principal, Depends(get_current_principal)],
    service: IdentityServiceDep,
) -> Principal:
    """Refuse a pending account from contact, messaging, or delegated action.

    FEAT-001 keeps sign-in, profile edits, and Age Attestation open while a
    pending account is blocked from every other owner action. A module applies
    this dependency to the routes that list, send, or accept contact.
    """
    await service.ensure_active(user_id=principal.userId)
    return principal
