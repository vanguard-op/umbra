"""Test harness for the connections module.

Each test gets an isolated SQLite database created from the ORM metadata, a fake
Redis for bearer sessions, configured provider consent values, and the module
router mounted at ``/v1``. No socket is opened (services/api/AGENTS.md).
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import event

from app.connections.config import ConnectionSettings
from app.connections.dependencies import get_connection_settings
from app.connections.router import router as connections_router
from app.errors import register_exception_handlers
from app.gateway.dependencies import get_database, get_redis
from app.gateway.principal import SessionStore
from app.persistence import Base
from app.persistence.database import Database
from app.persistence.models.enums import UserRole
from app.settings import Settings

CALLBACK_URI = "https://api.umbra.test/v1/connections/callback"


@pytest.fixture
def connection_settings() -> ConnectionSettings:
    """A complete provider configuration; a test may override one provider."""
    return ConnectionSettings(
        _env_file=None,
        google_client_id="google-client-id",
        google_redirect_uri=CALLBACK_URI,
        google_scopes=(
            "https://www.googleapis.com/auth/gmail.modify "
            "https://www.googleapis.com/auth/calendar"
        ),
        microsoft_client_id="microsoft-client-id",
        microsoft_redirect_uri=CALLBACK_URI,
        microsoft_scopes="offline_access Mail.ReadWrite Calendars.ReadWrite",
    )


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    path = tmp_path / "connections.sqlite3"
    database = Database(f"sqlite+aiosqlite:///{path}")

    @event.listens_for(database.engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection: object, _record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with database.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    try:
        yield database
    finally:
        await database.dispose()


@pytest.fixture
def app(
    database: Database,
    fake_redis,
    settings: Settings,
    connection_settings: ConnectionSettings,
) -> FastAPI:
    application = FastAPI()
    register_exception_handlers(application)
    application.include_router(connections_router, prefix="/v1")
    application.state.database = database
    application.state.redis = fake_redis
    application.state.settings = settings
    application.state.sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    application.dependency_overrides[get_database] = lambda: database
    application.dependency_overrides[get_redis] = lambda: fake_redis
    application.dependency_overrides[get_connection_settings] = lambda: connection_settings
    return application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


@pytest.fixture
async def auth(app: FastAPI) -> Callable[[str, UserRole], Awaitable[dict[str, str]]]:
    sessions: SessionStore = app.state.sessions

    async def issue(
        user_id: str, role: UserRole = UserRole.USER
    ) -> dict[str, str]:
        token, _ = await sessions.create(user_id=user_id, role=role)
        return {"Authorization": f"Bearer {token}"}

    return issue
