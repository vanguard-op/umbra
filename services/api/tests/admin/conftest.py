"""Test harness for the admin safety slice (C-002; FEAT-011, FEAT-014).

Each test gets an isolated SQLite database created from the ORM metadata, the
real admin services over it, and the in-memory Redis double for staff challenges,
codes, sessions, refresh credentials, and rate limits. Mail is a boundary fake:
the production SMTP sender is exercised by the identity tests.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import event

from app.admin.auth import AdminAuthService
from app.admin.dependencies import get_admin_auth_service
from app.admin.router import router as admin_router
from app.admin.tokens import AdminChallengeStore, AdminRefreshStore
from app.conversations.safety_jobs import SafetyJobsUnavailable
from app.errors import register_exception_handlers
from app.gateway.dependencies import get_database, get_redis
from app.gateway.idempotency import IdempotencyStore
from app.gateway.principal import SessionStore
from app.identity.tokens import EmailCodeStore
from app.persistence import Base
from app.persistence.database import Database
from app.persistence.models.identity import User
from app.settings import Settings

_CODE_TTL_SECONDS = 600
_CHALLENGE_TTL_SECONDS = 300


class FakeEmailSender:
    """Administrative mail boundary that records every delivered code."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str, int]] = []
        self.fail = False

    async def send_login_code(self, email: str, code: str, *, minutes: int) -> None:
        if self.fail:
            raise OSError("mail transport down")
        self.sent.append((email, code, minutes))

    async def send_registration_code(self, email: str, code: str, *, minutes: int) -> None:
        raise AssertionError("the admin surface never sends a registration code")

    def code_for(self, email: str) -> str:
        for sent_email, code, _minutes in reversed(self.sent):
            if sent_email == email:
                return code
        raise AssertionError(f"no admin code was delivered to {email}")


class FakeSafetyJobs:
    """The safety publisher as an in-memory port the admin tests can inspect."""

    def __init__(self) -> None:
        self.releases: list[str] = []
        self.fail = False

    async def enqueue_check(self, context, *, occurred_at) -> None:
        raise AssertionError("the admin surface never publishes a safety check")

    async def enqueue_release(self, *, hold_id: str, occurred_at) -> None:
        if self.fail:
            raise SafetyJobsUnavailable("the safety queue is unavailable")
        self.releases.append(hold_id)


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    path = tmp_path / "admin.sqlite3"
    database = Database(f"sqlite+aiosqlite:///{path}")

    @event.listens_for(database.engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with database.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    try:
        yield database
    finally:
        await database.dispose()


@pytest.fixture
def emails() -> FakeEmailSender:
    return FakeEmailSender()


@pytest.fixture
def safety_jobs() -> FakeSafetyJobs:
    return FakeSafetyJobs()


@pytest.fixture
def app(
    database: Database,
    fake_redis: Any,
    settings: Settings,
    emails: FakeEmailSender,
    safety_jobs: FakeSafetyJobs,
) -> FastAPI:
    application = FastAPI()
    register_exception_handlers(application)
    application.include_router(admin_router, prefix="/v1/admin")
    sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    application.state.database = database
    application.state.redis = fake_redis
    application.state.sessions = sessions
    application.state.idempotency = IdempotencyStore(
        fake_redis, settings.idempotency_ttl_seconds
    )
    application.state.safety_jobs = safety_jobs
    auth_service = AdminAuthService(
        database=database,
        challenges=AdminChallengeStore(fake_redis, _CHALLENGE_TTL_SECONDS),
        email_codes=EmailCodeStore(
            fake_redis, ttl_seconds=_CODE_TTL_SECONDS, max_attempts=5
        ),
        refresh_tokens=AdminRefreshStore(fake_redis, settings.refresh_token_ttl_days),
        sessions=sessions,
        email_sender=emails,
        access_token_ttl_seconds=settings.access_token_ttl_seconds,
        email_code_ttl_seconds=_CODE_TTL_SECONDS,
    )
    application.dependency_overrides[get_database] = lambda: database
    application.dependency_overrides[get_redis] = lambda: fake_redis
    application.dependency_overrides[get_admin_auth_service] = lambda: auth_service
    return application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


@pytest.fixture
def auth(
    app: FastAPI,
) -> Callable[..., Awaitable[dict[str, str]]]:
    sessions: SessionStore = app.state.sessions

    async def issue(user: User, *, second_factor: bool = True) -> dict[str, str]:
        token, _principal = await sessions.create(
            user_id=user.id,
            role=user.role,
            second_factor=second_factor,
        )
        return {"Authorization": f"Bearer {token}"}

    return issue


@pytest.fixture
def staff_session(
    client: httpx.AsyncClient, emails: FakeEmailSender
) -> Callable[[str], Awaitable[dict[str, Any]]]:
    """Sign an active staff account in through the full challenge flow."""

    async def sign_in(email: str) -> dict[str, Any]:
        challenge = await client.post(
            "/v1/admin/auth/challenges", json={"email": email}
        )
        assert challenge.status_code == 202, challenge.text
        payload = challenge.json()
        session = await client.post(
            "/v1/admin/auth/sessions",
            json={
                "challengeId": payload["challengeId"],
                "code": emails.code_for(email),
            },
        )
        assert session.status_code == 201, session.text
        return session.json()

    return sign_in


@pytest.fixture
def login(
    staff_session: Callable[[str], Awaitable[dict[str, Any]]],
) -> Callable[[str], Awaitable[dict[str, str]]]:
    async def headers(email: str) -> dict[str, str]:
        session = await staff_session(email)
        return {"Authorization": f"Bearer {session['accessToken']}"}

    return headers

