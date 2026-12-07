"""FastAPI application factory and process lifecycle (C-001, C-002, C-005).

The application owns one async database engine, one Redis client, and one
structured logging configuration for the process. Domain routers attach to the
``/v1`` and ``/v1/admin`` parents that the frozen contracts define, and the
private domain-context routers attach at the application root; the gateway
mounts them and holds no domain rules.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.errors import register_exception_handlers
from app.gateway.assetlinks import router as assetlinks_router
from app.gateway.health import router as health_router
from app.gateway.idempotency import IdempotencyStore
from app.gateway.middleware import RequestContextMiddleware
from app.gateway.principal import SessionStore
from app.gateway.redis import create_redis_client
from app.gateway.routes import admin_router, internal_router, owner_router
from app.persistence.database import Database
from app.settings import Settings, get_settings
from app.telemetry.logging import configure_logging

logger = logging.getLogger("app.lifecycle")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create process resources on startup and release them on shutdown."""
    settings: Settings = app.state.settings
    configure_logging(settings.log_level)

    database = Database(
        settings.database_url.get_secret_value(),
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_timeout_seconds=settings.database_pool_timeout_seconds,
        pool_recycle_seconds=settings.database_pool_recycle_seconds,
    )
    redis = create_redis_client(settings)
    app.state.database = database
    app.state.redis = redis
    app.state.sessions = SessionStore(redis, settings.access_token_ttl_seconds)
    app.state.idempotency = IdempotencyStore(redis, settings.idempotency_ttl_seconds)
    logger.info(
        "service started",
        extra={"environment": settings.environment, "buildVersion": settings.build_version},
    )
    try:
        yield
    finally:
        await redis.aclose()
        await database.dispose()
        logger.info("service stopped")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the gateway application around validated settings."""
    resolved = settings or get_settings()
    app = FastAPI(
        title="Umbra API",
        version=resolved.build_version,
        lifespan=lifespan,
    )
    app.state.settings = resolved

    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    app.include_router(health_router)
    app.include_router(assetlinks_router)
    app.include_router(owner_router, prefix="/v1")
    app.include_router(admin_router, prefix="/v1/admin")
    app.include_router(internal_router)
    return app


app = create_app()
