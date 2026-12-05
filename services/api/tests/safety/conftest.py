"""Test harness for the safety module.

Each test gets an isolated SQLite database created from the ORM metadata, the real
Conversation Service over that database for thread/message visibility, a fake
Redis for bearer sessions and rate limits, and a programmable C-004 classifier.
The public report surface is mounted at ``/v1`` and the C-005 check at the
application root, as production mounts them. No socket is opened.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import event

from app.errors import register_exception_handlers
from app.gateway.dependencies import get_database, get_redis
from app.gateway.idempotency import IdempotencyStore
from app.gateway.principal import SessionStore
from app.persistence import Base
from app.persistence.database import Database
from app.persistence.models.enums import UserRole
from app.safety.router import internal_router
from app.safety.router import router as safety_router
from app.settings import Settings
from tests.safety.safety_helpers import FakeClassifier


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    path = tmp_path / "safety.sqlite3"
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
def classifier() -> FakeClassifier:
    return FakeClassifier()


@pytest.fixture
def app(
    database: Database,
    fake_redis,
    settings: Settings,
    classifier: FakeClassifier,
) -> FastAPI:
    application = FastAPI()
    register_exception_handlers(application)
    application.include_router(safety_router, prefix="/v1")
    application.include_router(internal_router)
    application.state.settings = settings
    application.state.database = database
    application.state.redis = fake_redis
    application.state.settings = settings
    application.state.sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    application.state.idempotency = IdempotencyStore(fake_redis, settings.idempotency_ttl_seconds)
    application.state.safety_classifier = classifier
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
