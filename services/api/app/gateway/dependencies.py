"""HTTP gateway helpers: dependencies and request context. No domain rules live here."""

from __future__ import annotations

from fastapi import Request

from app.gateway.connector_client import ConnectorConnection, HttpConnectorClient
from app.gateway.idempotency import (
    IdempotencyStore,
    get_idempotency_store,
    require_idempotency_key,
)
from app.gateway.principal import (
    Principal,
    SessionStore,
    get_current_principal,
    get_session_store,
    require_roles,
    require_second_factor,
    require_staff,
)
from app.gateway.rate_limit import rate_limit
from app.gateway.redis import get_redis
from app.persistence.database import Database
from app.settings import Settings


def get_app_settings(request: Request) -> Settings:
    """Return the settings instance the application factory resolved."""
    return request.app.state.settings


def get_database(request: Request) -> Database:
    """Return the process-wide database handle created during startup."""
    return request.app.state.database


def get_connector_client(request: Request) -> HttpConnectorClient:
    """Return the process-wide C-006 connector client.

    The client is created on first use from the validated settings and cached on
    the application, so the base URL and timeout are read once. Tests replace it
    at the dependency boundary; no test opens a socket (services/api/AGENTS.md).
    """
    client = getattr(request.app.state, "connector_client", None)
    if client is None:
        settings: Settings = request.app.state.settings
        client = HttpConnectorClient(
            ConnectorConnection(
                base_url=settings.connector_service_url,
                timeout_seconds=settings.connector_service_timeout_seconds,
            )
        )
        request.app.state.connector_client = client
    return client


__all__ = [
    "Database",
    "IdempotencyStore",
    "Principal",
    "SessionStore",
    "Settings",
    "get_app_settings",
    "get_connector_client",
    "get_current_principal",
    "get_database",
    "get_idempotency_store",
    "get_redis",
    "get_session_store",
    "rate_limit",
    "require_idempotency_key",
    "require_roles",
    "require_second_factor",
    "require_staff",
]
