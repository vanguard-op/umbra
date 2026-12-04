"""HTTP gateway helpers: dependencies and request context. No domain rules live here."""

from __future__ import annotations

from fastapi import Request

from app.persistence.database import Database
from app.settings import Settings


def get_app_settings(request: Request) -> Settings:
    """Return the settings instance the application factory resolved."""
    return request.app.state.settings


def get_database(request: Request) -> Database:
    """Return the process-wide database handle created during startup."""
    return request.app.state.database
