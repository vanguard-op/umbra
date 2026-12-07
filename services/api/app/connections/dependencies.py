"""Composition for the connection routes.

Routers depend on the service, never on a session or a store, so the HTTP layer
holds no transaction and a test can replace the service at the boundary.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.connections.service import ConnectionService
from app.gateway.connector_client import HttpConnectorClient
from app.gateway.dependencies import get_app_settings, get_connector_client, get_database
from app.persistence.database import Database
from app.settings import Settings


def get_connection_service(
    database: Annotated[Database, Depends(get_database)],
    settings: Annotated[Settings, Depends(get_app_settings)],
    connector: Annotated[HttpConnectorClient, Depends(get_connector_client)],
) -> ConnectionService:
    """Build the connection service around the C-006 client and its callback."""
    return ConnectionService(
        database=database,
        connector=connector,
        callback_url=settings.connections_callback_url,
    )


ConnectionServiceDep = Annotated[ConnectionService, Depends(get_connection_service)]


__all__ = ["ConnectionServiceDep", "get_connection_service"]
