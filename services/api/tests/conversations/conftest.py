"""Test harness for the conversation module.

Each test gets an isolated SQLite database created from the ORM metadata, a fake
Redis for bearer sessions and idempotency, a fake Shadow Runtime turn client, and
the module routers mounted as production mounts them: the owner surface at
``/v1`` and the C-005 thread-context read at the application root. No socket is
opened; the service is exercised through ASGI.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

import httpx
import pytest
from conversation_helpers import FakeSafetyJobQueue, FakeTurnClient
from fastapi import FastAPI
from sqlalchemy import event

from app.actions.router import router as actions_router
from app.conversations.router import internal_router
from app.conversations.router import router as conversations_router
from app.errors import register_exception_handlers
from app.gateway.dependencies import get_database, get_redis
from app.gateway.idempotency import IdempotencyStore
from app.gateway.principal import SessionStore
from app.memory.router import router as memory_router
from app.persistence import Base
from app.persistence.database import Database
from app.persistence.models.enums import UserRole
from app.settings import Settings


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    path = tmp_path / "conversations.sqlite3"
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
def turn_client() -> FakeTurnClient:
    return FakeTurnClient()


@pytest.fixture
def safety_jobs() -> FakeSafetyJobQueue:
    return FakeSafetyJobQueue()


@pytest.fixture
def app(
    database: Database,
    fake_redis,
    settings: Settings,
    turn_client: FakeTurnClient,
    safety_jobs: FakeSafetyJobQueue,
) -> FastAPI:
    application = FastAPI()
    register_exception_handlers(application)
    application.include_router(conversations_router, prefix="/v1")
    application.include_router(actions_router, prefix="/v1")
    application.include_router(memory_router, prefix="/v1")
    application.include_router(internal_router)
    application.state.database = database
    application.state.redis = fake_redis
    application.state.settings = settings
    application.state.sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    application.state.idempotency = IdempotencyStore(
        fake_redis, settings.idempotency_ttl_seconds
    )
    application.state.turn_client = turn_client
    application.state.safety_jobs = safety_jobs
    application.dependency_overrides[get_database] = lambda: database
    application.dependency_overrides[get_redis] = lambda: fake_redis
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
