"""Composition for the connection routes.

Routers depend on the service, never on a session or a store, so the HTTP layer
holds no transaction and a test can replace the service at the boundary.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.connections.config import ConnectionSettings, get_connection_settings
from app.connections.service import ConnectionService
from app.gateway.dependencies import get_database
from app.persistence.database import Database


def get_connection_service(
    database: Annotated[Database, Depends(get_database)],
    settings: Annotated[ConnectionSettings, Depends(get_connection_settings)],
) -> ConnectionService:
    """Build the connection service around the process database and settings."""
    return ConnectionService(database=database, settings=settings)


ConnectionServiceDep = Annotated[ConnectionService, Depends(get_connection_service)]


__all__ = ["ConnectionServiceDep", "get_connection_service"]
