"""Acceptance harness for the C-006 connector boundary (FEAT-006, NFR-035).

The suite exercises the connector the way it ships: a real PostgreSQL database
provisioned from its Alembic revision, a real Redis store, and the real
VaultClient over HTTP against a local stub vault. Only the provider edge is
stubbed — through an httpx.MockTransport bound to the adapter registry — so no
test can reach a live Google, Microsoft, or Stripe endpoint (tests/AGENTS.md).

This module deliberately imports no connector module: it is imported before the
connector's top-level app package is placed on sys.path, and it must stay
importable in a process where a different area has already claimed that name.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import http.server
import json
import os
import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_PREFIX = "umbra_connector_acceptance"
POSTGRES_BASE = os.environ.get(
    "UMBRA_CONNECTOR_POSTGRES_URL",
    "postgresql+asyncpg://umbra:umbra-dev@localhost:5432",
).rstrip("/")
REDIS_BASE = os.environ.get(
    "UMBRA_CONNECTOR_REDIS_URL", "redis://localhost:6379"
).rstrip("/")
# A dedicated Redis database keeps the acceptance keys clear of a developer's
# session cache and makes the per-test flush deterministic.
REDIS_DATABASE = 9

VAULT_TOKEN = "acceptance-vault-token"
OAUTH_STATE_SECRET = "acceptance-oauth-state-secret-0123456789"
GOOGLE_REDIRECT_URI = "https://connector.internal/oauth/google/callback"
MICROSOFT_REDIRECT_URI = "https://connector.internal/oauth/microsoft/callback"
GOOGLE_WEBHOOK_AUDIENCE = (
    "https://connector.internal/internal/v1/provider-webhooks/google"
)
MICROSOFT_CLIENT_STATE = "acceptance-microsoft-client-state"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
CALLBACK_URL = "http://localhost:3000/settings/connections"

GMAIL_SEND_SCOPE = "https://www.googleapis.com/auth/gmail.send"
CALENDAR_EVENTS_SCOPE = "https://www.googleapis.com/auth/calendar.events"
MICROSOFT_MAIL_SCOPE = "Mail.Send"
MICROSOFT_CALENDAR_SCOPE = "Calendars.ReadWrite"
MICROSOFT_BASE_SCOPES = ("offline_access",)

GOOGLE_ACCESS_TOKEN = "acceptance-google-access-token"
GOOGLE_REFRESH_TOKEN = "acceptance-google-refresh-token"
MICROSOFT_ACCESS_TOKEN = "acceptance-microsoft-access-token"
MICROSOFT_REFRESH_TOKEN = "acceptance-microsoft-refresh-token"
GMAIL_MESSAGE_ID = "acceptance-gmail-message"
GOOGLE_EVENT_ID = "acceptance-calendar-event"
GRAPH_EVENT_ID = "acceptance-graph-event"

MIGRATIONS_ROOT = (
    Path(__file__).resolve().parents[2] / "services" / "connectors" / "app" / "db" / "migrations"
)


def unique_database_name() -> str:
    """Return a namespaced database name for one acceptance run."""
    return f"{DATABASE_PREFIX}_{uuid.uuid4().hex[:10]}"


def database_url(name: str) -> str:
    return f"{POSTGRES_BASE}/{name}"


def admin_database_url() -> str:
    return f"{POSTGRES_BASE}/postgres"


def redis_url(database: int = REDIS_DATABASE) -> str:
    parsed = urlsplit(REDIS_BASE)
    return f"{parsed.scheme}://{parsed.netloc}/{database}"


# ---------------------------------------------------------------------------
# Database provisioning and inspection
# ---------------------------------------------------------------------------


async def _run_admin(statement: str) -> None:
    engine = create_async_engine(admin_database_url(), isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as connection:
            await connection.execute(text(statement))
    finally:
        await engine.dispose()


def create_database(name: str) -> None:
    """Create the run's dedicated database; the identifier is generated here."""
    if not name.replace("_", "").isalnum():
        raise ValueError(f"unsafe acceptance database name: {name}")
    asyncio.run(_run_admin(f'CREATE DATABASE "{name}"'))


def drop_database(name: str) -> None:
    """Drop the run's database and every connection the service still holds."""
    if not name.replace("_", "").isalnum():
        raise ValueError(f"unsafe acceptance database name: {name}")
    asyncio.run(_run_admin(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))


def run_migrations(url: str) -> None:
    """Apply the connector's own Alembic revision to the acceptance database."""
    from alembic import command
    from alembic.config import Config

    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_ROOT))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")


async def _database_ping(url: str) -> bool:
    engine = create_async_engine(url)
    try:
        async with asyncio.timeout(5):
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
    finally:
        await engine.dispose()


def postgres_reachable() -> bool:
    return asyncio.run(_database_ping(admin_database_url()))


async def _redis_ping() -> bool:
    from redis.asyncio import Redis

    client = Redis.from_url(
        redis_url(), socket_connect_timeout=3, socket_timeout=3
    )
    try:
        await client.ping()
        return True
    except Exception:
        return False
    finally:
        await client.aclose()


def redis_reachable() -> bool:
    return asyncio.run(_redis_ping())


def _connection_row_query(connection_id: str) -> dict[str, Any] | None:
    async def query() -> dict[str, Any] | None:
        engine = create_async_engine(database_url(_CURRENT_DATABASE[0]))
        try:
            async with engine.connect() as connection:
                result = await connection.execute(
                    text(
                        "SELECT id, user_id, provider, scopes, status, token_ref, "
                        "connected_at, revoked_at FROM connector_connections "
                        "WHERE id = :id"
                    ),
                    {"id": connection_id},
                )
                row = result.mappings().first()
                return dict(row) if row is not None else None
        finally:
            await engine.dispose()

    return asyncio.run(query())


def connection_row(connection_id: str) -> dict[str, Any] | None:
    """Read one committed grant row straight from PostgreSQL."""
    return _connection_row_query(connection_id)


def _owner_rows_query(owner_id: str) -> list[dict[str, Any]]:
    async def query() -> list[dict[str, Any]]:
        engine = create_async_engine(database_url(_CURRENT_DATABASE[0]))
        try:
            async with engine.connect() as connection:
                result = await connection.execute(
                    text(
                        "SELECT id, status, token_ref, revoked_at "
                        "FROM connector_connections WHERE user_id = :owner"
                    ),
                    {"owner": owner_id},
                )
                return [dict(row) for row in result.mappings().all()]
        finally:
            await engine.dispose()

    return asyncio.run(query())


def owner_rows(owner_id: str) -> list[dict[str, Any]]:
    return _owner_rows_query(owner_id)


def delete_owner_rows(owner_id: str) -> None:
    async def run() -> None:
        engine = create_async_engine(database_url(_CURRENT_DATABASE[0]))
        try:
            async with engine.begin() as connection:
                await connection.execute(
                    text("DELETE FROM connector_connections WHERE user_id = :owner"),
                    {"owner": owner_id},
                )
        finally:
            await engine.dispose()

    asyncio.run(run())


def connection_columns() -> set[str]:
    """Return the column names of the connector's own table."""

    async def query() -> list[str]:
        engine = create_async_engine(database_url(_CURRENT_DATABASE[0]))
        try:
            async with engine.connect() as connection:
                result = await connection.execute(
                    text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_name = 'connector_connections'"
                    )
                )
                return [row[0] for row in result.all()]
        finally:
            await engine.dispose()

    return set(asyncio.run(query()))


_CURRENT_DATABASE: list[str] = [""]


def bind_database(name: str) -> None:
    """Record the run's database name for the synchronous inspection helpers."""
    _CURRENT_DATABASE[0] = name


# ---------------------------------------------------------------------------
# Redis helpers
# ---------------------------------------------------------------------------


def _sync_redis():
    import redis

    return redis.Redis.from_url(redis_url(), decode_responses=True)


def flush_redis() -> None:
    client = _sync_redis()
    try:
        client.flushdb()
    finally:
        client.close()


def redis_get(key: str) -> str | None:
    client = _sync_redis()
    try:
        return client.get(key)
    finally:
        client.close()


def redis_ttl(key: str) -> int:
    client = _sync_redis()
    try:
        return int(client.ttl(key))
    finally:
        client.close()


def redis_keys(pattern: str) -> list[str]:
    client = _sync_redis()
    try:
        return list(client.scan_iter(match=pattern))
    finally:
        client.close()


# ---------------------------------------------------------------------------
# Stub token vault (an external managed service; never a real one in a test)
# ---------------------------------------------------------------------------


@dataclass
class StoredSecret:
    owner_user_id: str
    provider: str
    token: dict[str, Any]


class StubVault:
    """In-memory token store behind the vault's documented HTTP surface."""

    def __init__(self) -> None:
        self.secrets: dict[str, StoredSecret] = {}
        self.deleted: list[str] = []
        self.store_calls = 0
        self.delete_calls = 0
        self.auth_headers: list[str] = []
        self._counter = 0

    def reset(self) -> None:
        self.secrets.clear()
        self.deleted.clear()
        self.store_calls = 0
        self.delete_calls = 0
        self.auth_headers.clear()
        self._counter = 0

    def store(self, payload: dict[str, Any]) -> str:
        self._counter += 1
        reference = f"acceptance-vault-ref-{self._counter}"
        self.secrets[reference] = StoredSecret(
            owner_user_id=str(payload.get("ownerUserId")),
            provider=str(payload.get("provider")),
            token=dict(payload.get("token") or {}),
        )
        return reference

    def secret(self, reference: str) -> StoredSecret:
        return self.secrets[reference]


class VaultServer:
    """A loopback HTTP server implementing the vault surface the client calls."""

    def __init__(self, vault: StubVault, token: str = VAULT_TOKEN) -> None:
        self.vault = vault
        self.token = token
        self._server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), _VaultRequestHandler
        )
        self._server.vault = vault  # type: ignore[attr-defined]
        self._server.token = token  # type: ignore[attr-defined]
        self._thread = threading.Thread(
            target=self._server.serve_forever, name="acceptance-vault", daemon=True
        )
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._started = False

    def start(self) -> None:
        self._thread.start()
        self._started = True

    def stop(self) -> None:
        if not self._started:
            self._server.server_close()
            return
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)
        self._started = False


class _VaultRequestHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        """Silence the access log; a test run keeps only its own reporting."""

    def _authorized(self) -> bool:
        header = self.headers.get("Authorization", "")
        self.server.vault.auth_headers.append(header)  # type: ignore[attr-defined]
        expected = f"Bearer {self.server.token}"  # type: ignore[attr-defined]
        return header == expected

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw)
        except ValueError:
            return {}
        return payload if isinstance(payload, dict) else {}

    def _send(self, status: int, payload: dict[str, Any] | None = None) -> None:
        body = b"" if payload is None else json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._send(200, {"status": "ok"})
            return
        if not self._authorized():
            self._send(401, {"error": "unauthorized"})
            return
        prefix = "/v1/secrets/"
        reference = self.path[len(prefix):] if self.path.startswith(prefix) else ""
        stored = self.server.vault.secrets.get(reference)
        if stored is None:
            self._send(404, {"error": "not_found"})
            return
        self._send(200, {"token": stored.token})

    def do_POST(self) -> None:  # noqa: N802
        if not self._authorized():
            self._send(401, {"error": "unauthorized"})
            return
        if self.path != "/v1/secrets":
            self._send(404, {"error": "not_found"})
            return
        payload = self._read_json()
        self.server.vault.store_calls += 1
        reference = self.server.vault.store(payload)
        self._send(201, {"reference": reference})

    def do_DELETE(self) -> None:  # noqa: N802
        if not self._authorized():
            self._send(401, {"error": "unauthorized"})
            return
        prefix = "/v1/secrets/"
        reference = self.path[len(prefix):] if self.path.startswith(prefix) else ""
        self.server.vault.delete_calls += 1
        self.server.vault.deleted.append(reference)
        self.server.vault.secrets.pop(reference, None)
        self._send(204)


# ---------------------------------------------------------------------------
# Stub provider edge
# ---------------------------------------------------------------------------


def b64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def b64url_int(value: int) -> str:
    return b64url(value.to_bytes((value.bit_length() + 7) // 8 or 1, "big"))


class GoogleKeys:
    """A local RSA key set standing in for Google's published OIDC keys."""

    def __init__(self) -> None:
        self._key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.kid = "acceptance-google-key-1"

    def jwks(self) -> dict[str, Any]:
        numbers = self._key.public_key().public_numbers()
        return {
            "keys": [
                {
                    "kty": "RSA",
                    "alg": "RS256",
                    "use": "sig",
                    "kid": self.kid,
                    "n": b64url_int(numbers.n),
                    "e": b64url_int(numbers.e),
                }
            ]
        }

    def sign(self, claims: dict[str, Any], *, kid: str | None = None) -> str:
        header = {"alg": "RS256", "typ": "JWT", "kid": kid or self.kid}
        signing_input = (
            b64url(json.dumps(header, separators=(",", ":")).encode("utf-8"))
            + "."
            + b64url(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
        )
        signature = self._key.sign(
            signing_input.encode("ascii"), padding.PKCS1v15(), hashes.SHA256()
        )
        return f"{signing_input}.{b64url(signature)}"


@dataclass(frozen=True)
class RecordedCall:
    """One request the connector made toward a provider edge."""

    method: str
    url: str
    headers: dict[str, str]
    body: bytes

    @property
    def host(self) -> str:
        return urlsplit(self.url).hostname or ""

    @property
    def path(self) -> str:
        return urlsplit(self.url).path

    @property
    def form(self) -> dict[str, list[str]]:
        return parse_qs(self.body.decode("utf-8"))

    @property
    def json_body(self) -> Any:
        return json.loads(self.body or b"null")


class ProviderStub:
    """A local provider edge that records every call and answers deterministically."""

    def __init__(self) -> None:
        self.keys = GoogleKeys()
        self.calls: list[RecordedCall] = []
        self.granted_scopes: dict[str, tuple[str, ...]] = {}

    def reset(self) -> None:
        self.calls.clear()
        self.granted_scopes.clear()

    @property
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._handle)

    def calls_to(self, host: str) -> list[RecordedCall]:
        return [call for call in self.calls if call.host == host]

    def call_count(self) -> int:
        return len(self.calls)

    def last_call_to(self, host: str) -> RecordedCall:
        matches = self.calls_to(host)
        if not matches:
            raise AssertionError(f"no call reached {host}")
        return matches[-1]

    async def _handle(self, request: httpx.Request) -> httpx.Response:
        call = RecordedCall(
            method=request.method,
            url=str(request.url),
            headers={key.lower(): value for key, value in request.headers.items()},
            body=request.content,
        )
        self.calls.append(call)
        host = call.host
        path = call.path

        if host == "oauth2.googleapis.com" and path == "/token":
            scopes = self.granted_scopes.get(
                "google", (GMAIL_SEND_SCOPE, CALENDAR_EVENTS_SCOPE)
            )
            return httpx.Response(
                200,
                json={
                    "access_token": GOOGLE_ACCESS_TOKEN,
                    "refresh_token": GOOGLE_REFRESH_TOKEN,
                    "expires_in": 3600,
                    "token_type": "Bearer",
                    "scope": " ".join(scopes),
                },
            )
        if host == "oauth2.googleapis.com" and path == "/revoke":
            return httpx.Response(200)
        if host == "login.microsoftonline.com" and path.endswith("/token"):
            scopes = self.granted_scopes.get(
                "microsoft", (MICROSOFT_MAIL_SCOPE, MICROSOFT_CALENDAR_SCOPE)
            )
            return httpx.Response(
                200,
                json={
                    "access_token": MICROSOFT_ACCESS_TOKEN,
                    "refresh_token": MICROSOFT_REFRESH_TOKEN,
                    "expires_in": 3600,
                    "token_type": "Bearer",
                    "scope": " ".join((*MICROSOFT_BASE_SCOPES, *scopes)),
                },
            )
        if host == "www.googleapis.com" and path == "/oauth2/v3/certs":
            return httpx.Response(200, json=self.keys.jwks())
        if host == "www.googleapis.com" and path.startswith(
            "/calendar/v3/calendars/primary/events"
        ):
            if request.method == "DELETE":
                return httpx.Response(204)
            return httpx.Response(200, json={"id": GOOGLE_EVENT_ID})
        if host == "gmail.googleapis.com" and path.endswith("/messages/send"):
            return httpx.Response(200, json={"id": GMAIL_MESSAGE_ID})
        if host == "graph.microsoft.com" and path.endswith("/me/sendMail"):
            return httpx.Response(202)
        if host == "graph.microsoft.com" and path.startswith("/v1.0/me/events"):
            if request.method == "DELETE":
                return httpx.Response(204)
            return httpx.Response(200, json={"id": GRAPH_EVENT_ID})
        if host == "api.stripe.com":
            return httpx.Response(200, json={"id": "acceptance-stripe-object"})
        raise AssertionError(f"unexpected provider call: {request.method} {request.url}")


# ---------------------------------------------------------------------------
# Webhook construction
# ---------------------------------------------------------------------------


def google_webhook_body(
    *, kind: str, connection_id: str, reason: str | None = None
) -> bytes:
    payload: dict[str, Any] = {
        "kind": kind,
        "connectionId": connection_id,
        "occurredAt": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    }
    if reason:
        payload["reason"] = reason
    return json.dumps(payload, separators=(",", ":")).encode("utf-8")


def microsoft_webhook_body(
    *, connection_id: str, change_type: str = "deleted", client_state: str = MICROSOFT_CLIENT_STATE
) -> bytes:
    payload = {
        "value": [
            {
                "clientState": client_state,
                "changeType": change_type,
                "connectionId": connection_id,
                "occurredAt": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            }
        ]
    }
    return json.dumps(payload, separators=(",", ":")).encode("utf-8")


def google_oidc_token(
    keys: GoogleKeys,
    *,
    audience: str = GOOGLE_WEBHOOK_AUDIENCE,
    expires_in: int = 300,
) -> str:
    now = int(datetime.now(UTC).timestamp())
    return keys.sign(
        {
            "iss": "https://accounts.google.com",
            "aud": audience,
            "iat": now,
            "exp": now + expires_in,
        }
    )


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def iso_after(minutes: int) -> str:
    return (datetime.now(UTC) + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z")


def state_digest(provider: str, raw_body: bytes) -> str:
    return hashlib.sha256(f"{provider}:".encode("ascii") + raw_body).hexdigest()


def state_value(authorization_url: str) -> str:
    """Return the signed state embedded in a provider consent URL."""
    return parse_qs(urlsplit(authorization_url).query)["state"][0]


MESSAGING_PARAMETERS: dict[str, Any] = {
    "recipient": "rae.molina@example.test",
    "subject": "Dinner on Friday",
    "body": "Dinner is booked for Friday at 19:30.",
}


def scheduling_parameters() -> dict[str, Any]:
    return {
        "title": "Dinner with Rae",
        "startsAt": iso_after(90),
        "endsAt": iso_after(150),
        "participants": ["rae.molina@example.test"],
        "location": "Osteria Nord",
    }


def execution_payload(
    connection: dict[str, Any],
    owner_id: str,
    idempotency_key: str,
    *,
    category: str = "messaging",
    target_service: str = "email",
    parameters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one C-006 ExecutionRequest for a connected grant."""
    return {
        "actionId": f"acceptance-action-{idempotency_key}",
        "ownerUserId": owner_id,
        "connectionId": connection["id"],
        "category": category,
        "targetService": target_service,
        "parameters": parameters or dict(MESSAGING_PARAMETERS),
        "idempotencyKey": idempotency_key,
    }

