"""Composition helpers for the connector routes.

Routes depend on the OAuth flow, the grant store, and the lifecycle webhook
service, never on a session or a provider client. Tests replace these
dependencies at the FastAPI boundary.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from app.config import Settings
from app.db.repository import ConnectionStore
from app.db.session import Database
from app.oauth.flow import OAuthFlow
from app.providers.registry import ProviderRegistry
from app.revocation import RevocationService
from app.vault.client import VaultClient
from app.webhooks.lifecycle import LifecycleWebhooks


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_database(request: Request) -> Database:
    return request.app.state.database


def get_redis(request: Request):
    return request.app.state.redis


def get_vault(request: Request) -> VaultClient:
    return request.app.state.vault


def get_registry(request: Request) -> ProviderRegistry:
    return request.app.state.registry


def get_connections(request: Request) -> ConnectionStore:
    return request.app.state.connections


def get_oauth_flow(request: Request) -> OAuthFlow:
    return request.app.state.oauth_flow


def get_lifecycle_webhooks(request: Request) -> LifecycleWebhooks:
    return request.app.state.lifecycle_webhooks


def get_revocation(request: Request) -> RevocationService:
    return request.app.state.revocation


SettingsDep = Annotated[Settings, Depends(get_settings)]
DatabaseDep = Annotated[Database, Depends(get_database)]
RedisDep = Annotated[object, Depends(get_redis)]
VaultDep = Annotated[VaultClient, Depends(get_vault)]
RegistryDep = Annotated[ProviderRegistry, Depends(get_registry)]
ConnectionsDep = Annotated[ConnectionStore, Depends(get_connections)]
OAuthFlowDep = Annotated[OAuthFlow, Depends(get_oauth_flow)]
LifecycleDep = Annotated[LifecycleWebhooks, Depends(get_lifecycle_webhooks)]
RevocationDep = Annotated[RevocationService, Depends(get_revocation)]

__all__ = [
    "ConnectionsDep",
    "DatabaseDep",
    "LifecycleDep",
    "OAuthFlowDep",
    "RegistryDep",
    "RevocationDep",
    "SettingsDep",
    "VaultDep",
    "get_connections",
    "get_database",
    "get_lifecycle_webhooks",
    "get_oauth_flow",
    "get_redis",
    "get_registry",
    "get_revocation",
    "get_settings",
    "get_vault",
]
