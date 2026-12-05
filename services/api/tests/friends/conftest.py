"""Test harness for the friend graph module.

Each test gets an isolated SQLite database created from the ORM metadata, a fake
Redis for bearer sessions and idempotency, and the module router mounted at
``/v1``. No socket is opened; the service is exercised through ASGI.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import event

from app.errors import register_exception_handlers
from app.friends.router import router as friends_router
from app.gateway.dependencies import get_database, get_redis
from app.gateway.idempotency import IdempotencyStore
from app.gateway.principal import SessionStore
from app.notifications.clients import EmailMessage
from app.notifications.config import NotificationSettings, get_notification_settings
from app.notifications.dependencies import get_notification_dispatcher
from app.notifications.dispatch import NotificationDispatcher
from app.persistence import Base
from app.persistence.database import Database
from app.persistence.models.enums import UserRole
from app.settings import Settings


class RecordingEmailClient:
    """The transactional email boundary, recording messages and failing on demand."""

    def __init__(self) -> None:
        self.messages: list[EmailMessage] = []
        self.error: Exception | None = None

    async def send(self, message: EmailMessage) -> str | None:
        if self.error is not None:
            raise self.error
        self.messages.append(message)
        return "email-receipt"


@pytest.fixture
def outbox() -> RecordingEmailClient:
    """The invite email recorder the friend-invite tests inspect."""
    return RecordingEmailClient()


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    path = tmp_path / "friends.sqlite3"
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
    outbox: RecordingEmailClient,
) -> FastAPI:
    application = FastAPI()
    register_exception_handlers(application)
    application.include_router(friends_router, prefix="/v1")
    application.state.database = database
    application.state.redis = fake_redis
    application.state.settings = settings
    application.state.sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    application.state.idempotency = IdempotencyStore(
        fake_redis, settings.idempotency_ttl_seconds
    )
    notification_settings = NotificationSettings(_env_file=None)
    application.dependency_overrides[get_database] = lambda: database
    application.dependency_overrides[get_redis] = lambda: fake_redis
    application.dependency_overrides[get_notification_settings] = (
        lambda: notification_settings
    )
    application.dependency_overrides[get_notification_dispatcher] = (
        lambda: NotificationDispatcher(settings=notification_settings, email=outbox)
    )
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
