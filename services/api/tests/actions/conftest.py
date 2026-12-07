"""Test harness for the actions module.

Each test gets an isolated SQLite database created from the ORM metadata, a fake
Redis for bearer sessions and idempotency, and the module router mounted as the
production gateway mounts it, at ``/v1``. The services are built with a
controllable clock so expiry happens deterministically, and execution runs
against the recorded C-006 client, grant read, and thread-consent read instead of
a network. No socket is opened.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

import httpx
import pytest
from action_helpers import NOW, MutableClock
from execution_helpers import (
    FakeConnector,
    FakeGrants,
    FakeThreadScope,
    no_sleep,
)
from fastapi import FastAPI
from sqlalchemy import event

from app.actions.dependencies import (
    get_action_execution_service,
    get_action_service,
)
from app.actions.execution import ActionExecutionService
from app.actions.router import router as actions_router
from app.actions.service import ActionService
from app.errors import register_exception_handlers
from app.gateway.dependencies import get_database, get_redis
from app.gateway.idempotency import IdempotencyStore
from app.gateway.principal import SessionStore
from app.persistence import Base
from app.persistence.database import Database
from app.persistence.models.enums import UserRole
from app.settings import Settings


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    path = tmp_path / "actions.sqlite3"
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
def clock() -> MutableClock:
    return MutableClock(NOW)


@pytest.fixture
def service(database: Database, clock: MutableClock) -> ActionService:
    return ActionService(database=database, clock=clock)


@pytest.fixture
def connector() -> FakeConnector:
    return FakeConnector()


@pytest.fixture
def grants() -> FakeGrants:
    return FakeGrants()


@pytest.fixture
def thread_scope() -> FakeThreadScope:
    return FakeThreadScope()


@pytest.fixture
def execution(
    database: Database,
    clock: MutableClock,
    connector: FakeConnector,
    grants: FakeGrants,
    thread_scope: FakeThreadScope,
) -> ActionExecutionService:
    """The executor with the test clock, recorded connector, and thread facts."""
    return ActionExecutionService(
        database=database,
        connector=connector,
        connections=grants,
        thread_scope=thread_scope,
        clock=clock,
        sleep=no_sleep,
    )


@pytest.fixture
def app(
    database: Database,
    fake_redis,
    settings: Settings,
    service: ActionService,
    execution: ActionExecutionService,
) -> FastAPI:
    application = FastAPI()
    register_exception_handlers(application)
    application.include_router(actions_router, prefix="/v1")
    application.state.database = database
    application.state.redis = fake_redis
    application.state.settings = settings
    application.state.sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    application.state.idempotency = IdempotencyStore(
        fake_redis, settings.idempotency_ttl_seconds
    )
    application.dependency_overrides[get_database] = lambda: database
    application.dependency_overrides[get_redis] = lambda: fake_redis
    application.dependency_overrides[get_action_service] = lambda: service
    application.dependency_overrides[get_action_execution_service] = lambda: execution
    return application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


@pytest.fixture
async def auth(app: FastAPI) -> Callable[[str], Awaitable[dict[str, str]]]:
    sessions: SessionStore = app.state.sessions

    async def issue(user_id: str) -> dict[str, str]:
        token, _ = await sessions.create(user_id=user_id, role=UserRole.USER)
        return {"Authorization": f"Bearer {token}"}

    return issue
