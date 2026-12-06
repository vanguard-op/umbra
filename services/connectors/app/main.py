"""FastAPI application factory and process lifecycle (C-006).

The process owns one async database engine, one Redis client, one vault client,
and one provider registry. Provider adapters are built from typed settings; no
route branches on a provider name.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.asyncio import Redis

from app.api.actions import router as actions_router
from app.api.connections import router as connections_router
from app.api.health import router as health_router
from app.api.oauth import router as oauth_router
from app.api.webhooks import router as webhooks_router
from app.config import Settings, get_settings
from app.db.repository import SqlConnectionStore
from app.db.session import Database
from app.oauth.flow import OAuthFlow
from app.oauth.state import OAuthStateStore
from app.observability import RequestContextMiddleware, configure_logging
from app.problems import register_exception_handlers
from app.providers.registry import ProviderRegistry
from app.revocation import RevocationService
from app.vault.client import VaultClient
from app.webhooks.lifecycle import LifecycleWebhooks

logger = logging.getLogger("app.lifecycle")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create process resources on startup and release them on shutdown."""
    settings: Settings = app.state.settings
    configure_logging(settings.log_level)

    database = Database(settings.database_url.get_secret_value())
    redis = Redis.from_url(
        settings.redis_url.get_secret_value(),
        encoding="utf-8",
        decode_responses=True,
    )
    vault = VaultClient(
        settings.vault_url,
        settings.vault_token.get_secret_value(),
        timeout=settings.vault_timeout_seconds,
    )
    registry = ProviderRegistry(settings)
    connections = SqlConnectionStore(database)
    state_store = OAuthStateStore(
        redis,
        secret=settings.oauth_state_secret.get_secret_value(),
        ttl_seconds=settings.oauth_state_ttl_seconds,
    )
    revocation = RevocationService(
        connections=connections,
        vault=vault,
        redis=redis,
        deletion_queue=settings.vault_deletion_queue,
    )

    app.state.database = database
    app.state.redis = redis
    app.state.vault = vault
    app.state.registry = registry
    app.state.connections = connections
    app.state.oauth_flow = OAuthFlow(
        settings=settings,
        registry=registry,
        state_store=state_store,
        vault=vault,
        connections=connections,
    )
    app.state.lifecycle_webhooks = LifecycleWebhooks(
        registry=registry,
        redis=redis,
        revocation=revocation,
        replay_ttl_seconds=settings.webhook_replay_ttl_seconds,
    )
    app.state.revocation = revocation

    logger.info(
        "connector service started",
        extra={"environment": settings.environment, "buildVersion": settings.build_version},
    )
    try:
        yield
    finally:
        await redis.aclose()
        await database.dispose()
        logger.info("connector service stopped")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the connector application around validated settings."""
    resolved = settings or get_settings()
    app = FastAPI(
        title="Umbra Connector Service",
        version=resolved.build_version,
        lifespan=lifespan,
    )
    app.state.settings = resolved
    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    app.include_router(health_router)
    app.include_router(oauth_router)
    app.include_router(connections_router)
    app.include_router(actions_router)
    app.include_router(webhooks_router)
    return app


app = create_app()


__all__ = ["app", "create_app", "lifespan"]
