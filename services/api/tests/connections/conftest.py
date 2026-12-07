"""Test harness for the connections module.

Each test gets an isolated SQLite database created from the ORM metadata, a fake
Redis for bearer sessions, and a C-006 connector stub. The connector is the
authority for grants and token material, so the tests never seed a local
connection row. No socket is opened (services/api/AGENTS.md).
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import event

from app.connections.router import router as connections_router
from app.errors import register_exception_handlers
from app.gateway.connector_contract import (
    ConnectionAuthorizationHandoffModel,
    ConnectionAuthorizationRequestModel,
    GrantListModel,
    GrantViewModel,
)
from app.gateway.dependencies import get_connector_client, get_database, get_redis
from app.gateway.principal import SessionStore
from app.persistence import Base
from app.persistence.database import Database
from app.persistence.models.enums import UserRole
from app.settings import Settings

CALLBACK_URI = "http://localhost:3000/settings/connections"


class StubConnector:
    """The C-006 connection surface with no socket, recording each call."""

    def __init__(self) -> None:
        self.grants: list[GrantViewModel] = []
        self.authorization = ConnectionAuthorizationHandoffModel(
            authorizationUrl="https://provider.example/authorize?state=signed",
            expiresAt=datetime.now(UTC) + timedelta(minutes=10),
        )
        self.authorization_requests: list[ConnectionAuthorizationRequestModel] = []
        self.list_calls: list[str] = []
        self.revoked: list[str] = []
        self.failure: Exception | None = None
        self.revoke_failure: Exception | None = None

    def fail(self, failure: Exception) -> None:
        self.failure = failure

    async def create_connection_authorization(
        self, request: ConnectionAuthorizationRequestModel
    ) -> ConnectionAuthorizationHandoffModel:
        if self.failure is not None:
            raise self.failure
        self.authorization_requests.append(request)
        return self.authorization

    async def list_connections(self, *, user_id: str) -> GrantListModel:
        if self.failure is not None:
            raise self.failure
        self.list_calls.append(user_id)
        return GrantListModel(
            items=[grant for grant in self.grants if grant.user_id == user_id]
        )

    async def revoke_connection(self, connection_id: str) -> None:
        if self.revoke_failure is not None:
            raise self.revoke_failure
        if self.failure is not None:
            raise self.failure
        self.revoked.append(connection_id)
        self.grants = [
            grant.model_copy(update={"status": "revoked", "revoked_at": datetime.now(UTC)})
            if grant.id == connection_id
            else grant
            for grant in self.grants
        ]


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
def connector() -> StubConnector:
    return StubConnector()


@pytest.fixture
def app(
    database: Database,
    fake_redis,
    settings: Settings,
    connector: StubConnector,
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
    application.dependency_overrides[get_connector_client] = lambda: connector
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
