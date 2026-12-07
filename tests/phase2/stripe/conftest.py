"""Acceptance configuration for the Stripe purchase lifecycle (issue #310).

Run it with the Compose data services up and the acceptance flag set:

    docker compose up -d
    UMBRA_STRIPE_ACCEPTANCE=1 uv run pytest tests/phase2/stripe -s

The connector runs in its own process because both services ship a top-level
`app` package (test-process imports the API gateway). PostgreSQL is a fresh
database provisioned from the connector's Alembic revision, Redis is the real
Compose instance, and the vault is a loopback HTTP stub. Only Stripe is a local
test-mode stub, bound as the adapter transport inside the connector process
(tests/AGENTS.md: no test reaches a live provider).

The API side runs in this process against SQLite from the API's own ORM
metadata. It seeds actions through the product's ActionService and executes
them through the real C-006 HTTP client against the connector process, so the
test covers the gateway-to-connector boundary rather than a fake of it.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import http.server
import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import create_async_engine

REPO_ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
CONNECTORS_ROOT = REPO_ROOT / "services" / "connectors"
API_ROOT = REPO_ROOT / "services" / "api"
API_TEST_HELPERS = API_ROOT / "tests" / "actions"

ACCEPTANCE_FLAG = "UMBRA_STRIPE_ACCEPTANCE"
REDIS_DATABASE = 9
VAULT_TOKEN = "stripe-acceptance-vault-token"
OAUTH_STATE_SECRET = "stripe-acceptance-oauth-state-secret-0123456789"
STRIPE_SECRET = "sk_test_acceptance"
STRIPE_WEBHOOK_SECRET = "whsec_stripe_acceptance"
CALLBACK_URL = "http://localhost:3000/settings/connections"
LOG_PATH = Path("/tmp/opencode/umbra-stripe-acceptance/connector.log")
DATABASE_PREFIX = "umbra_stripe_acceptance"

for _path in (str(HERE), str(API_ROOT)):
    if _path not in sys.path:
        sys.path.insert(0, _path)
if str(API_TEST_HELPERS) not in sys.path:
    sys.path.insert(0, str(API_TEST_HELPERS))

# The API application imports settings at module load; give it a typed, local
# connection string even though the test database itself is SQLite.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://umbra:umbra-dev@127.0.0.1:5432/umbra",
)
os.environ.setdefault("REDIS_URL", "redis://127.0.0.1:6379/0")
os.environ.setdefault("BUILD_VERSION", "stripe-acceptance")
os.environ.setdefault("ENVIRONMENT", "test")

# The connector and the gateway both ship a top-level `app` package. This
# conftest imports the gateway, so it runs only in a scoped invocation (like the
# C-006 acceptance suite) and only when the acceptance flag is set. Otherwise the
# modules are ignored and the ordinary workspace run collects them without
# importing either service.
_ACCEPTANCE_ON = os.environ.get(ACCEPTANCE_FLAG) == "1"
_loaded_app = sys.modules.get("app")
_FOREIGN_APP = _loaded_app is not None and not str(
    getattr(_loaded_app, "__path__", [""])[0]
).startswith(str(API_ROOT))
API_IMPORTED = _ACCEPTANCE_ON and not _FOREIGN_APP

if not API_IMPORTED:
    collect_ignore_glob = ["test_*.py"]
else:
    from action_helpers import (
        MutableClock,
        create_thread,
        create_user,
        propose,
        set_rule,
    )
    from execution_helpers import (
        FakeGrant,
        FakeGrants,
        FakeThreadScope,
        no_sleep,
    )
    from report import StripeRunReport
    from stripe_test_mode import (
        DEFAULT_CARD,
        TEST_CARDS,
    )

from app.actions.execution import ActionExecutionService  # noqa: E402
from app.actions.service import ActionService  # noqa: E402
from app.gateway.connector_client import (  # noqa: E402
    ConnectorConnection,
    HttpConnectorClient,
)
from app.gateway.connector_contract import ProviderEventModel  # noqa: E402
from app.persistence import Base  # noqa: E402
from app.persistence.database import Database  # noqa: E402
from app.persistence.models.enums import (  # noqa: E402
    ActionCategory,
    ActionClass,
    ConnectionProvider,
    ConnectionStatus,
    PolicyDecision,
    TargetService,
)
from app.settings import Settings  # noqa: E402

# ---------------------------------------------------------------------------
# Reachability and database provisioning
# ---------------------------------------------------------------------------


def _postgres_candidates() -> list[str]:
    configured = [
        os.environ.get("UMBRA_STRIPE_POSTGRES_URL"),
        os.environ.get("UMBRA_CONNECTOR_POSTGRES_URL"),
    ]
    return [
        item.rstrip("/")
        for item in [*configured, "postgresql+asyncpg://umbra:umbra-dev@127.0.0.1:55432",
                     "postgresql+asyncpg://umbra:umbra-dev@127.0.0.1:5432"]
        if item
    ]


def _redis_candidates() -> list[str]:
    configured = [
        os.environ.get("UMBRA_STRIPE_REDIS_URL"),
        os.environ.get("UMBRA_CONNECTOR_REDIS_URL"),
    ]
    return [
        item.rstrip("/")
        for item in [*configured, "redis://127.0.0.1:56379", "redis://127.0.0.1:6379"]
        if item
    ]


async def _ping_postgres(base: str) -> bool:
    engine = create_async_engine(f"{base}/postgres")
    try:
        async with asyncio.timeout(3):
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
    finally:
        await engine.dispose()


async def _ping_redis(base: str) -> bool:
    from redis.asyncio import Redis

    client = Redis.from_url(f"{base}/{REDIS_DATABASE}", socket_connect_timeout=3)
    try:
        async with asyncio.timeout(3):
            await client.ping()
        return True
    except Exception:
        return False
    finally:
        await client.aclose()


def detect_postgres() -> str:
    for base in _postgres_candidates():
        if asyncio.run(_ping_postgres(base)):
            return base
    pytest.fail(
        "PostgreSQL is not reachable for the Stripe acceptance suite; start the "
        "Compose data services with 'docker compose up -d'"
    )


def detect_redis() -> str:
    for base in _redis_candidates():
        if asyncio.run(_ping_redis(base)):
            return base
    pytest.fail(
        "Redis is not reachable for the Stripe acceptance suite; start the "
        "Compose data services with 'docker compose up -d'"
    )


async def _admin(base: str, statement: str) -> None:
    engine = create_async_engine(f"{base}/postgres", isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as connection:
            await connection.execute(text(statement))
    finally:
        await engine.dispose()


def create_database(base: str, name: str) -> None:
    if not name.replace("_", "").isalnum():
        raise ValueError(f"unsafe acceptance database name: {name}")
    asyncio.run(_admin(base, f'CREATE DATABASE "{name}"'))


def drop_database(base: str, name: str) -> None:
    if not name.replace("_", "").isalnum():
        raise ValueError(f"unsafe acceptance database name: {name}")
    asyncio.run(_admin(base, f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))


def flush_redis(base: str) -> None:
    from redis import Redis

    client = Redis.from_url(f"{base}/{REDIS_DATABASE}", decode_responses=True)
    try:
        client.flushdb()
    finally:
        client.close()


# ---------------------------------------------------------------------------
# Loopback token vault (an external managed service, stubbed over HTTP)
# ---------------------------------------------------------------------------


class StubVault:
    """In-memory token store behind the vault's documented HTTP surface."""

    def __init__(self) -> None:
        self.secrets: dict[str, dict[str, Any]] = {}
        self.deleted: list[str] = []
        self._counter = 0

    def store(self, payload: dict[str, Any]) -> str:
        self._counter += 1
        reference = f"stripe-acceptance-vault-{self._counter}"
        self.secrets[reference] = payload
        return reference


class VaultServer:
    """A loopback HTTP server implementing the vault routes VaultClient calls."""

    def __init__(self, vault: StubVault, token: str = VAULT_TOKEN) -> None:
        self.vault = vault
        self.token = token
        self._server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), _VaultRequestHandler
        )
        self._server.vault = vault  # type: ignore[attr-defined]
        self._server.token = token  # type: ignore[attr-defined]
        self._thread = threading.Thread(
            target=self._server.serve_forever, name="stripe-acceptance-vault", daemon=True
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
    def log_message(self, format: str, *args: Any) -> None:
        """Silence the access log; a test run keeps only its own reporting."""

    def _authorized(self) -> bool:
        header = self.headers.get("Authorization", "")
        return header == f"Bearer {self.server.token}"  # type: ignore[attr-defined]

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

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send(200, {"status": "ok"})
            return
        if not self._authorized():
            self._send(401, {"error": "unauthorized"})
            return
        prefix = "/v1/secrets/"
        reference = self.path[len(prefix):] if self.path.startswith(prefix) else ""
        stored = self.server.vault.secrets.get(reference)  # type: ignore[attr-defined]
        if stored is None:
            self._send(404, {"error": "not_found"})
            return
        self._send(200, {"token": stored.get("token")})

    def do_POST(self) -> None:
        if not self._authorized():
            self._send(401, {"error": "unauthorized"})
            return
        if self.path != "/v1/secrets":
            self._send(404, {"error": "not_found"})
            return
        reference = self.server.vault.store(self._read_json())  # type: ignore[attr-defined]
        self._send(201, {"reference": reference})

    def do_DELETE(self) -> None:
        if not self._authorized():
            self._send(401, {"error": "unauthorized"})
            return
        prefix = "/v1/secrets/"
        reference = self.path[len(prefix):] if self.path.startswith(prefix) else ""
        self.server.vault.deleted.append(reference)  # type: ignore[attr-defined]
        self.server.vault.secrets.pop(reference, None)  # type: ignore[attr-defined]
        self._send(204)


# ---------------------------------------------------------------------------
# Connector process and its C-006 / test-control surface
# ---------------------------------------------------------------------------


@dataclass
class ConnectorService:
    """The running connector and its Stripe test-mode control surface."""

    base_url: str
    process: subprocess.Popen[bytes]
    log_path: Path
    _client: httpx.Client = field(init=False)

    def __post_init__(self) -> None:
        self._client = httpx.Client(base_url=self.base_url, timeout=30.0)

    def close(self) -> None:
        self._client.close()

    def health(self) -> httpx.Response:
        return self._client.get("/health")

    def reset(self) -> None:
        self._client.post("/__test__/stripe/reset")

    def choose_card(self, number: str) -> None:
        response = self._client.post("/__test__/stripe/card", json={"number": number})
        assert response.status_code == 200, response.text

    def fail_next(self, count: int) -> None:
        response = self._client.post(
            "/__test__/stripe/failures", json={"count": count}
        )
        assert response.status_code == 200, response.text

    def stripe_state(self) -> dict[str, Any]:
        response = self._client.get("/__test__/stripe/state")
        assert response.status_code == 200, response.text
        return response.json()

    def complete(self, payment_intent_id: str) -> dict[str, Any]:
        response = self._client.post(
            f"/__test__/stripe/payments/{payment_intent_id}/complete"
        )
        assert response.status_code == 200, response.text
        return response.json()["event"]

    def abandon(self, payment_intent_id: str) -> dict[str, Any]:
        response = self._client.post(
            f"/__test__/stripe/payments/{payment_intent_id}/abandon"
        )
        assert response.status_code == 200, response.text
        return response.json()["event"]

    def connect(self, owner_user_id: str, card: str) -> str:
        """Save a card through the product's Stripe consent and callback routes."""
        self.choose_card(card)
        started = self._client.post(
            "/internal/v1/connections/authorizations",
            json={
                "ownerUserId": owner_user_id,
                "provider": "stripe",
                "callbackUrl": CALLBACK_URL,
            },
        )
        assert started.status_code == 201, started.text
        sessions = self.stripe_state()["sessions"]
        latest = sessions[-1]
        success_url = latest["successUrl"]
        state = parse_qs(urlsplit(success_url).query)["state"][0]
        completed = self._client.post(
            "/internal/v1/connections/oauth/callbacks",
            json={"state": state, "code": latest["id"]},
        )
        assert completed.status_code == 200, completed.text
        body = completed.json()
        assert body["outcome"] == "connected", body
        connection = body["connection"]
        assert connection["provider"] == "stripe"
        assert connection["scopes"].split() == [
            "stripe.payment_method.read",
            "stripe.charge",
            "stripe.refund",
        ]
        return connection["id"]

    def execute(self, payload: dict[str, Any]) -> httpx.Response:
        return self._client.post("/internal/v1/executions", json=payload)

    def undo(self, action_id: str, payload: dict[str, Any]) -> httpx.Response:
        return self._client.post(
            f"/internal/v1/executions/{action_id}/undo", json=payload
        )

    def relay_webhook(self, event: dict[str, Any]) -> dict[str, Any]:
        """Relay a Stripe event the way the gateway does: signed raw body."""
        raw_body = json.dumps(event, separators=(",", ":")).encode("utf-8")
        moment = int(time.time())
        digest = hmac.new(
            STRIPE_WEBHOOK_SECRET.encode("utf-8"),
            f"{moment}.".encode("ascii") + raw_body,
            hashlib.sha256,
        ).hexdigest()
        response = self._client.post(
            "/internal/v1/provider-webhooks/stripe",
            json={
                "rawBody": raw_body.decode("utf-8"),
                "signature": f"t={moment},v1={digest}",
                "contentType": "application/json",
                "receivedAt": datetime.now(UTC).isoformat(),
            },
        )
        assert response.status_code == 200, response.text
        return response.json()


def _wait_for_health(service: ConnectorService, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("the connector process exited before becoming ready")
        try:
            response = service.health()
            if response.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    raise TimeoutError("the connector process did not become healthy")


def _connector_environment(
    *, database_url: str, redis_url: str, vault_url: str
) -> dict[str, str]:
    environment = dict(os.environ)
    environment.update(
        {
            "CONNECTOR_ENVIRONMENT": "test",
            "CONNECTOR_BUILD_VERSION": "stripe-acceptance",
            "CONNECTOR_LOG_LEVEL": "WARNING",
            "CONNECTOR_DATABASE_URL": database_url,
            "CONNECTOR_REDIS_URL": f"{redis_url}/{REDIS_DATABASE}",
            "CONNECTOR_VAULT_URL": vault_url,
            "CONNECTOR_VAULT_TOKEN": VAULT_TOKEN,
            "CONNECTOR_OAUTH_STATE_SECRET": OAUTH_STATE_SECRET,
            "CONNECTOR_GOOGLE_CLIENT_ID": "stripe-acceptance-google",
            "CONNECTOR_GOOGLE_CLIENT_SECRET": "stripe-acceptance-google-secret",
            "CONNECTOR_GOOGLE_REDIRECT_URI": "https://connector.internal/oauth/google/callback",
            "CONNECTOR_GOOGLE_WEBHOOK_AUDIENCE": (
                "https://connector.internal/internal/v1/provider-webhooks/google"
            ),
            "CONNECTOR_MICROSOFT_CLIENT_ID": "stripe-acceptance-microsoft",
            "CONNECTOR_MICROSOFT_CLIENT_SECRET": "stripe-acceptance-microsoft-secret",
            "CONNECTOR_MICROSOFT_REDIRECT_URI": (
                "https://connector.internal/oauth/microsoft/callback"
            ),
            "CONNECTOR_MICROSOFT_WEBHOOK_CLIENT_STATE": "stripe-acceptance-client-state",
            "CONNECTOR_STRIPE_SECRET_KEY": STRIPE_SECRET,
            "CONNECTOR_STRIPE_WEBHOOK_SECRET": STRIPE_WEBHOOK_SECRET,
            "CONNECTOR_STRIPE_REDIRECT_URI": (
                "https://connector.internal/oauth/stripe/callback"
            ),
            "CONNECTOR_ALLOWED_RETURN_URLS": "http://localhost:3000,umbra://connections",
            "STRIPE_ACCEPTANCE_MIGRATE": "1",
        }
    )
    return environment


@pytest.fixture(scope="session")
def stripe_services(tmp_path_factory: pytest.TempPathFactory) -> Iterator[ConnectorService]:
    """Boot the connector against PostgreSQL, Redis, a stub vault, and Stripe test mode."""
    if os.environ.get(ACCEPTANCE_FLAG) != "1":
        pytest.skip(
            "set UMBRA_STRIPE_ACCEPTANCE=1 with the Compose data services to run "
            "the Stripe purchase-lifecycle acceptance suite"
        )
    postgres_base = detect_postgres()
    redis_base = detect_redis()
    database_name = f"{DATABASE_PREFIX}_{os.urandom(5).hex()}"
    create_database(postgres_base, database_name)
    vault = StubVault()
    vault_server = VaultServer(vault)
    vault_server.start()
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    log_handle = LOG_PATH.open("wb")
    port_file = tmp_path_factory.mktemp("connector") / "port"
    environment = _connector_environment(
        database_url=f"{postgres_base}/{database_name}",
        redis_url=redis_base,
        vault_url=vault_server.url,
    )
    process = subprocess.Popen(
        [sys.executable, str(HERE / "connector_process.py"), "--port-file", str(port_file)],
        cwd=str(CONNECTORS_ROOT),
        env=environment,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
    )
    service: ConnectorService | None = None
    try:
        deadline = time.monotonic() + 60
        while not port_file.exists() and time.monotonic() < deadline:
            if process.poll() is not None:
                break
            time.sleep(0.05)
        if not port_file.exists():
            raise RuntimeError(
                f"the connector did not publish a port; see {LOG_PATH}"
            )
        port = int(port_file.read_text().strip())
        service = ConnectorService(
            base_url=f"http://127.0.0.1:{port}",
            process=process,
            log_path=LOG_PATH,
        )
        _wait_for_health(service, process)
        flush_redis(redis_base)
        yield service
    finally:
        if service is not None:
            service.close()
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        log_handle.close()
        vault_server.stop()
        drop_database(postgres_base, database_name)


@pytest.fixture
def connector(stripe_services: ConnectorService) -> Iterator[ConnectorService]:
    """A clean Stripe test-mode account, and the one-charge ledger guard."""
    stripe_services.reset()
    yield stripe_services
    state = stripe_services.stripe_state()
    assert state["chargesCreated"] <= 1, state
    assert state["refundsCreated"] <= 1, state


# ---------------------------------------------------------------------------
# API-side execution
# ---------------------------------------------------------------------------


class RecordingNotifier:
    """Record the owner notices the execution path raises (FEAT-006, NFR-004)."""

    def __init__(self) -> None:
        self.failures: list[tuple[str, str]] = []
        self.authentication: list[tuple[str, str]] = []
        self.approvals: list[tuple[str, str, str]] = []

    async def approval_requested(
        self, *, owner_user_id: str, action_id: str, approval_id: str
    ) -> None:
        self.approvals.append((owner_user_id, action_id, approval_id))

    async def execution_failed(self, *, owner_user_id: str, action_id: str) -> None:
        self.failures.append((owner_user_id, action_id))

    async def authentication_required(
        self, *, owner_user_id: str, action_id: str
    ) -> None:
        self.authentication.append((owner_user_id, action_id))


@pytest.fixture(scope="session")
def stripe_report() -> Iterator[StripeRunReport]:
    report = StripeRunReport()
    yield report
    path = report.write()
    print(f"\nStripe acceptance report: {path}")
    for line in report.lines():
        print(line)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "stripe_acceptance: Stripe purchase lifecycle against Stripe test mode",
    )


@pytest.fixture
async def api_database(tmp_path: Path) -> AsyncIterator[Database]:
    database = Database(f"sqlite+aiosqlite:///{tmp_path / 'stripe.sqlite3'}")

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
def api_settings(stripe_services: ConnectorService) -> Settings:
    return Settings(
        _env_file=None,
        environment="test",
        build_version="stripe-acceptance",
        database_url="postgresql+asyncpg://umbra:umbra-dev@127.0.0.1:5432/umbra",
        redis_url="redis://127.0.0.1:6379/0",
        connector_service_url=stripe_services.base_url,
        connector_service_timeout_seconds=15.0,
    )


@pytest.fixture
def clock() -> MutableClock:
    return MutableClock()


@pytest.fixture
def action_service(api_database: Database, clock: MutableClock) -> ActionService:
    return ActionService(database=api_database, clock=clock)


@pytest.fixture
def grants() -> FakeGrants:
    return FakeGrants()


@pytest.fixture
def thread_scope() -> FakeThreadScope:
    return FakeThreadScope()


@pytest.fixture
def notifier() -> RecordingNotifier:
    return RecordingNotifier()


@pytest.fixture
def execution(
    api_database: Database,
    api_settings: Settings,
    clock: MutableClock,
    grants: FakeGrants,
    thread_scope: FakeThreadScope,
    notifier: RecordingNotifier,
) -> ActionExecutionService:
    connector = HttpConnectorClient(
        ConnectorConnection(
            base_url=api_settings.connector_service_url,
            timeout_seconds=api_settings.connector_service_timeout_seconds,
        )
    )
    kwargs: dict[str, Any] = {
        "database": api_database,
        "connector": connector,
        "connections": grants,
        "thread_scope": thread_scope,
        "clock": clock,
        "sleep": no_sleep,
    }
    import inspect

    if "notifier" in inspect.signature(ActionExecutionService).parameters:
        kwargs["notifier"] = notifier
    return ActionExecutionService(**kwargs)


def execution_supports_notifier() -> bool:
    import inspect

    return "notifier" in inspect.signature(ActionExecutionService).parameters


# ---------------------------------------------------------------------------
# Scenario helpers
# ---------------------------------------------------------------------------


@dataclass
class PurchaseScenario:
    """One owner, thread, and connected Stripe grant ready to execute."""

    owner: Any
    thread: Any
    connection_id: str


async def connect_purchase(
    *,
    database: Database,
    service: ActionService,
    grants: FakeGrants,
    connector: ConnectorService,
    card: str | None = None,
    decision: PolicyDecision | None = None,
    spend_limit_cents: int = 50_000,
    owner: Any | None = None,
) -> PurchaseScenario:
    """Seed an owner and a grant through the product's own routes."""
    card = card or "4242424242424242"
    decision = decision or PolicyDecision.ALLOW
    dana = owner or await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=decision,
        spend_limit_cents=spend_limit_cents,
        approval_window_minutes=120 if decision is PolicyDecision.ASK else None,
    )
    connection_id = connector.connect(dana.id, card)
    grants.by_target[TargetService.STRIPE] = FakeGrant(
        id=connection_id,
        provider=ConnectionProvider.STRIPE,
        scopes="stripe.payment_method.read stripe.charge stripe.refund",
        status=ConnectionStatus.ACTIVE,
    )
    return PurchaseScenario(owner=dana, thread=thread, connection_id=connection_id)


async def propose_purchase(
    *,
    service: ActionService,
    database: Database,
    scenario: PurchaseScenario,
    amount_cents: int = 2500,
    merchant: str = "The Ivy",
) -> Any:
    result = await propose(
        service,
        database,
        owner=scenario.owner,
        thread=scenario.thread,
        category=ActionClass.PURCHASE,
        target_service=TargetService.STRIPE,
        cost_cents=amount_cents,
        parameters={
            "merchant": merchant,
            "amountCents": amount_cents,
            "currency": "USD",
        },
    )
    return result


def execution_payload(
    *,
    owner_user_id: str,
    connection_id: str,
    idempotency_key: str,
    amount_cents: int = 2500,
    action_id: str = "stripe-acceptance-action",
) -> dict[str, Any]:
    """A C-006 ExecutionRequest for one purchase."""
    return {
        "actionId": action_id,
        "ownerUserId": owner_user_id,
        "connectionId": connection_id,
        "category": "purchase",
        "targetService": "stripe",
        "parameters": {
            "merchant": "The Ivy",
            "amountCents": amount_cents,
            "currency": "USD",
        },
        "idempotencyKey": idempotency_key,
    }


def undo_payload(
    *,
    connection_id: str,
    payment_intent_id: str,
    idempotency_key: str,
) -> dict[str, Any]:
    """A C-006 UndoRequest for one purchase."""
    return {
        "connectionId": connection_id,
        "category": "purchase",
        "targetService": "stripe",
        "externalReference": payment_intent_id,
        "idempotencyKey": idempotency_key,
    }


def provider_event(ack: dict[str, Any]) -> ProviderEventModel:
    event = ack.get("event")
    assert event is not None, ack
    return ProviderEventModel.model_validate(event)


__all__ = [
    "CALLBACK_URL",
    "DEFAULT_CARD",
    "STRIPE_SECRET",
    "STRIPE_WEBHOOK_SECRET",
    "TEST_CARDS",
    "ConnectorService",
    "PurchaseScenario",
    "RecordingNotifier",
    "connect_purchase",
    "execution_payload",
    "execution_supports_notifier",
    "propose_purchase",
    "provider_event",
    "undo_payload",
]
