"""Shared stack helpers for the Phase 1 gate acceptance suite.

The gate runs against the stack the way it ships: PostgreSQL, Redis, the object
store, the API, the Shadow Runtime, the Model Gateway, and both web clients
(`tests/AGENTS.md`). These helpers only bootstrap a scenario — create an owner
through the real auth routes, seed a staff reviewer, read the sink the mail
transport delivered to, and remove the rows the scenario created. They never
replace the boundary under test.

The module is inert unless ``UMBRA_GATE_INTEGRATION=1``; ``tests/api/conftest.py``
skips the gate modules without it.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import redis.asyncio as redis
from sqlalchemy import bindparam, text
from sqlalchemy.ext.asyncio import create_async_engine

API_URL = os.environ.get("UMBRA_GATE_API_URL", "http://127.0.0.1:8000")
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://umbra:umbra-dev@localhost:5432/umbra")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
MAIL_PATH = Path(os.environ.get("UMBRA_GATE_MAIL_PATH", "/tmp/opencode/umbra-mail.jsonl"))
API_LOG_PATH = os.environ.get("UMBRA_GATE_API_LOG")

EMAIL_DOMAIN = "gate.umbra.test"
_CODE_PATTERN = re.compile(r"\b(\d{6})\b")

# Session cookie names from the web and admin clients. The gate sets them in a
# browser only after the API issued the session through the product routes.
OWNER_COOKIE = "umbra_session"
ADMIN_COOKIE = "umbra_admin_session"


@dataclass(frozen=True)
class Owner:
    """The tokens and user projection the product returned for one owner."""

    email: str
    session: dict[str, Any]

    @property
    def token(self) -> str:
        return self.session["accessToken"]

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}

    @property
    def user(self) -> dict[str, Any]:
        return self.session["user"]


def unique_email(label: str) -> str:
    """Return a namespaced synthetic address unique to one scenario."""
    return f"{label}.{uuid.uuid4().hex[:12]}@{EMAIL_DOMAIN}"


def api_client(*, headers: dict[str, str] | None = None) -> httpx.AsyncClient:
    """Build an HTTP client against the booted gateway."""
    return httpx.AsyncClient(base_url=API_URL, headers=headers or {}, timeout=30.0)


def redis_client() -> redis.Redis:
    """Build a Redis client over the same store the gateway uses."""
    return redis.from_url(REDIS_URL, decode_responses=True)


def database_url() -> str:
    """Return the async connection URL the gateway uses."""
    return DATABASE_URL


async def reset_rate_limits(client: redis.Redis) -> None:
    """Remove the per-address and per-principal counters a prior scenario left."""
    cursor = 0
    while True:
        cursor, keys = await client.scan(cursor=cursor, match="ratelimit:*", count=500)
        if keys:
            await client.delete(*keys)
        if cursor == 0:
            break


async def issue_email_code(client: redis.Redis, email: str, purpose: str) -> str:
    """Issue the one-time code the real mail transport would have delivered."""
    from app.identity.tokens import EmailCodeStore

    store = EmailCodeStore(client, ttl_seconds=600, max_attempts=5)
    return await store.issue(email, purpose)


async def create_owner(
    http: httpx.AsyncClient,
    redis: redis.Redis,
    *,
    label: str,
    display_name: str | None = None,
    attested: bool = True,
    time_zone: str = "Europe/Berlin",
) -> Owner:
    """Create one owner through the age-attestation and email-code routes (FEAT-001)."""
    email = unique_email(label)
    response = await http.post("/v1/auth/age-attestations", json={"isAdult": True})
    assert response.status_code == 201, response.text
    attestation = response.json()["attestationToken"]

    code = await issue_email_code(redis, email, "registration")
    response = await http.post(
        "/v1/auth/email-code-sessions",
        json={
            "email": email,
            "code": code,
            "attestationToken": attestation if attested else None,
        },
    )
    assert response.status_code == 201, response.text
    session = response.json()
    owner = Owner(email=email, session=session)
    if display_name is not None:
        response = await http.patch(
            "/v1/users/me",
            json={"displayName": display_name, "timeZone": time_zone},
            headers=owner.headers,
        )
        assert response.status_code == 200, response.text
        owner = Owner(email=email, session={**session, "user": response.json()})
    return owner


async def sign_in_owner(
    http: httpx.AsyncClient, redis: redis.Redis, *, email: str
) -> dict[str, Any]:
    """Sign an existing owner in through the email-code route."""
    code = await issue_email_code(redis, email, "sign_in")
    response = await http.post(
        "/v1/auth/email-code-sessions", json={"email": email, "code": code}
    )
    assert response.status_code == 201, response.text
    return response.json()


async def seed_staff(email: str, *, role: str = "trust_safety_lead") -> str:
    """Insert an active staff account the admin challenge route can sign in."""
    from app.persistence.models.enums import UserLocale, UserRole, UserStatus

    engine = create_async_engine(database_url())
    user_id = str(uuid.uuid4())
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(
                    "INSERT INTO users "
                    "(id, display_name, email, locale, time_zone, role, "
                    "age_attested_at, status, created_at) "
                    "VALUES (:id, :display_name, :email, :locale, :zone, :role, "
                    "CURRENT_TIMESTAMP, :status, CURRENT_TIMESTAMP)"
                ),
                {
                    "id": user_id,
                    "display_name": "Rae Molina",
                    "email": email,
                    "locale": UserLocale.EN_US.value,
                    "zone": "Europe/Berlin",
                    "role": UserRole(role).value,
                    "status": UserStatus.ACTIVE.value,
                },
            )
    finally:
        await engine.dispose()
    return user_id


def wait_for_mail(email: str, *, timeout: float = 15.0) -> dict[str, Any]:
    """Return the newest sink record delivered to ``email``.

    The sink appends a line per accepted message, so the loop waits on the
    recorded delivery rather than a fixed sleep.
    """
    deadline = datetime.now(UTC) + timedelta(seconds=timeout)
    while datetime.now(UTC) < deadline:
        if MAIL_PATH.exists():
            matches = []
            for line in MAIL_PATH.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                record = json.loads(line)
                if email in record.get("to", ""):
                    matches.append(record)
            if matches:
                return matches[-1]
        import time

        time.sleep(0.1)
    raise AssertionError(f"no mail was delivered to {email} from the sink")


async def sign_in_staff(
    http: httpx.AsyncClient, *, email: str, allow_seeded_code: bool = True
) -> dict[str, Any]:
    """Sign a seeded staff account in through the two-factor challenge route (C-002).

    The gate boots the real mail sink, so the challenge route delivers the code
    through ``SmtpEmailSender``. The Compose ``api-integration`` CI job does not
    configure SMTP; there the challenge route answers 503 and the harness seeds
    the same one-time code directly in Redis, then still exchanges it through
    ``POST /v1/admin/auth/sessions``. Set ``allow_seeded_code=False`` when a test
    must prove the mail transport itself delivered the code.
    """
    from app.admin.auth import code_identity
    from app.admin.tokens import ADMIN_CODE_PURPOSE, AdminChallengeStore
    from app.identity.tokens import EmailCodeStore

    response = await http.post("/v1/admin/auth/challenges", json={"email": email})
    seeded = False
    if response.status_code == 503 and allow_seeded_code:
        client = redis_client()
        try:
            challenge_id, _expires = await AdminChallengeStore(
                client, 300
            ).issue(email)
            code = await EmailCodeStore(
                client, ttl_seconds=600, max_attempts=5
            ).issue(code_identity(email), ADMIN_CODE_PURPOSE)
        finally:
            await client.aclose()
        seeded = True
    else:
        assert response.status_code == 202, response.text
        challenge_id = response.json()["challengeId"]
        try:
            record = wait_for_mail(email)
        except AssertionError:
            if not allow_seeded_code:
                raise
            client = redis_client()
            try:
                code = await EmailCodeStore(
                    client, ttl_seconds=600, max_attempts=5
                ).issue(code_identity(email), ADMIN_CODE_PURPOSE)
            finally:
                await client.aclose()
            seeded = True
        else:
            match = _CODE_PATTERN.search(record["body"])
            assert match is not None, record
            code = match.group(1)

    response = await http.post(
        "/v1/admin/auth/sessions",
        json={"challengeId": challenge_id, "code": code},
    )
    assert response.status_code == 201, response.text
    session = response.json()
    if seeded:
        session["seededSecondFactor"] = True
    return session


def session_cookie(session: dict[str, Any], *, staff: bool = False) -> str:
    """Encode the client session cookie the browser clients read (NFR-019)."""
    now = datetime.now(UTC)
    access_expiry = now + timedelta(seconds=session.get("expiresIn", 1800))
    refresh_expiry = now + timedelta(days=30)
    payload: dict[str, Any] = {
        "accessToken": session["accessToken"],
        "refreshToken": session["refreshToken"],
        "accessTokenExpiresAt": access_expiry.isoformat().replace("+00:00", "Z"),
        "refreshTokenExpiresAt": refresh_expiry.isoformat().replace("+00:00", "Z"),
    }
    if staff:
        payload["user"] = {
            "id": session["user"]["id"],
            "displayName": session["user"]["displayName"],
            "role": session["user"]["role"],
        }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


async def cleanup_owners(emails: Iterable[str]) -> None:
    """Delete every row a scenario created for its synthetic owners."""
    addresses = list(emails)
    if not addresses:
        return
    engine = create_async_engine(database_url())
    try:
        async with engine.begin() as connection:
            ids = [
                row[0]
                for row in (
                    await connection.execute(
                        text("SELECT id FROM users WHERE email IN :emails").bindparams(
                            bindparam("emails", expanding=True)
                        ),
                        {"emails": addresses},
                    )
                )
            ]
            if not ids:
                return
            params = {"ids": ids}
            threads = [
                row[0]
                for row in (
                    await connection.execute(
                        text(
                            "SELECT DISTINCT thread_id FROM thread_participants "
                            "WHERE user_id IN :ids"
                        ).bindparams(bindparam("ids", expanding=True)),
                        params,
                    )
                )
            ]
            actions = [
                row[0]
                for row in (
                    await connection.execute(
                        text("SELECT id FROM actions WHERE owner_user_id IN :ids").bindparams(
                            bindparam("ids", expanding=True)
                        ),
                        params,
                    )
                )
            ]
            messages = [
                row[0]
                for row in (
                    await connection.execute(
                        text(
                            "SELECT id FROM messages "
                            "WHERE sender_user_id IN :ids OR thread_id IN :threads"
                        ).bindparams(
                            bindparam("ids", expanding=True),
                            bindparam("threads", expanding=True),
                        ),
                        {**params, "threads": threads or [""]},
                    )
                )
            ]
            shadows = [
                row[0]
                for row in (
                    await connection.execute(
                        text("SELECT id FROM shadows WHERE user_id IN :ids").bindparams(
                            bindparam("ids", expanding=True)
                        ),
                        params,
                    )
                )
            ]
            groups = [
                row[0]
                for row in (
                    await connection.execute(
                        text("SELECT id FROM friend_groups WHERE owner_id IN :ids").bindparams(
                            bindparam("ids", expanding=True)
                        ),
                        params,
                    )
                )
            ]

            await _delete(
                connection,
                "reports",
                {"reporter_user_id": ids, "thread_id": threads, "message_id": messages},
            )
            await _delete(
                connection,
                "message_holds",
                {"reviewed_by_user_id": ids, "message_id": messages},
            )
            await _delete(connection, "approvals", {"owner_user_id": ids, "action_id": actions})
            await _delete(connection, "actions", {"owner_user_id": ids, "thread_id": threads})
            await _delete(
                connection,
                "shadow_memories",
                {"shadow_id": shadows, "source_thread_id": threads, "source_message_id": messages},
            )
            await _delete(
                connection,
                "messages",
                {"id": messages, "sender_user_id": ids, "thread_id": threads},
            )
            await _delete(
                connection,
                "thread_participants",
                {"thread_id": threads, "user_id": ids},
            )
            await _delete(connection, "threads", {"id": threads})
            await _delete(connection, "invites", {"owner_id": ids})
            await _delete(connection, "friend_group_members", {"user_id": ids, "group_id": groups})
            await _delete(connection, "friend_groups", {"owner_id": ids})
            await _delete(connection, "friendships", {"requester_id": ids, "addressee_id": ids})
            await _delete(connection, "blocks", {"user_id": ids, "blocked_user_id": ids})
            await _delete(connection, "policy_rules", {"user_id": ids})
            await _delete(connection, "notification_preferences", {"user_id": ids})
            await _delete(connection, "passkey_credentials", {"user_id": ids})
            await _delete(connection, "memory_embeddings", {"shadow_id": shadows})
            await _delete(connection, "shadows", {"user_id": ids})
            await _delete(connection, "audit_events", {"actor_id": ids})
            await _delete(connection, "users", {"id": ids})
    finally:
        await engine.dispose()


async def _delete(connection, table: str, matches: dict[str, list[str]]) -> None:
    """Delete rows in ``table`` matching any of the supplied column lists."""
    clauses = []
    values: dict[str, Any] = {}
    for index, (column, entries) in enumerate(matches.items()):
        if not entries:
            continue
        key = f"value_{index}"
        clauses.append(f"{column} IN :{key}")
        values[key] = entries
    if not clauses:
        return
    statement = text(f"DELETE FROM {table} WHERE " + " OR ".join(clauses))
    for key in values:
        statement = statement.bindparams(bindparam(key, expanding=True))
    await connection.execute(statement, values)


def read_api_events(
    path: str | Path | None = None, *, start: int = 0
) -> list[dict[str, Any]]:
    """Return the structured analytics records the API process logged."""
    value = path or API_LOG_PATH
    if not value:
        return []
    target = Path(value)
    if not target.exists():
        return []
    records: list[dict[str, Any]] = []
    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    for line in lines[start:]:
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if "event" in record and (
            "eventId" in record
            or (
                isinstance(record.get("event_id"), str)
                and record["event_id"].startswith("EVT-")
            )
        ):
            records.append(record)
    return records


def event_log_size(path: str | Path | None = None) -> int:
    """Return the current number of lines so a test can read only new records."""
    value = path or API_LOG_PATH
    if not value:
        return 0
    target = Path(value)
    if not target.exists():
        return 0
    return len(target.read_text(encoding="utf-8", errors="replace").splitlines())


async def wait_for_events(
    predicate, *, timeout: float = 5.0, path: str | Path | None = None, start: int = 0
) -> list[dict[str, Any]]:
    """Wait until at least one logged analytics record satisfies ``predicate``."""
    deadline = datetime.now(UTC) + timedelta(seconds=timeout)
    while datetime.now(UTC) < deadline:
        records = [
            record
            for record in read_api_events(path, start=start)
            if predicate(record)
        ]
        if records:
            return records
        await asyncio.sleep(0.1)
    return []
