"""Composition for the identity routes.

Routers depend on the service, never on a session or a store, so the HTTP layer
holds no transaction and the tests can replace the whole service at the boundary.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from redis.asyncio import Redis

from app.gateway.dependencies import get_app_settings, get_database
from app.gateway.redis import get_redis
from app.identity.config import get_identity_settings
from app.identity.email import SmtpEmailSender
from app.identity.events import LogAnalyticsEmitter
from app.identity.passkeys import WebAuthnPasskeyService
from app.identity.repository import IdentityStores, SqlUserStore
from app.identity.service import IdentityService
from app.identity.storage import S3PhotoStore
from app.identity.tokens import AttestationStore, EmailCodeStore, RefreshTokenStore
from app.persistence.database import Database
from app.policy.service import PolicyService
from app.shadows.repository import SqlShadowStore
from app.shadows.service import ShadowService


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
        )
        service = IdentityService(
            stores=IdentityStores(users=SqlUserStore(session)),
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
            analytics=LogAnalyticsEmitter(app_version=settings.build_version),
            email_sender=SmtpEmailSender.from_settings(identity_settings),
            photos=S3PhotoStore.from_settings(identity_settings),
            commit=session.commit,
            access_token_ttl_seconds=settings.access_token_ttl_seconds,
            email_code_ttl_seconds=identity_settings.email_code_ttl_seconds,
        )
        yield service


IdentityServiceDep = Annotated[IdentityService, Depends(get_identity_service)]
