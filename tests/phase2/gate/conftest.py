"""Phase 2 Public Launch gate (issue #311; FEAT-006, FEAT-007, FEAT-008, FEAT-010, FEAT-014).

The gate runs against the stack the way it ships: PostgreSQL, Redis, the gateway
booted with `uvicorn app.main:app`, and a loopback C-006 connector stub for the
provider edge (tests/AGENTS.md: no test reaches a live provider). The Phase 1
suite in `tests/api/test_gate_*.py` covers identity, social, conversation, and
admin behavior; this suite covers the Public Launch slice — connections, action
parameters and approval binding, purchase authentication and refunds, the action
log, and the Phase 2 telemetry.

Run it with the data services up and the API booted:

    docker compose up -d
    uv run uvicorn app.main:app --app-dir services/api --port 8000
    UMBRA_PHASE2_GATE=1 uv run pytest tests/phase2/gate

Without `UMBRA_PHASE2_GATE=1` the modules are collected and skipped, so the
ordinary workspace run stays green. The purchase and telemetry modules start
their own API over the C-006 stub on a free loopback port, so they can drive an
execution without the connector process; the contract, migration, and action-log
modules read the API the operator booted.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
API_ROOT = REPO_ROOT / "services" / "api"
GATE_DIR = Path(__file__).resolve().parent


def _dotenv(name: str) -> str | None:
    """Read one value from the repository's local .env, when it exists."""
    path = REPO_ROOT / ".env"
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith(f"{name}="):
            value = line.split("=", 1)[1].strip().strip('"').strip("'")
            return value or None
    return None


def _setting(name: str, fallback: str) -> str:
    return os.environ.get(name) or _dotenv(name) or fallback


# The running API reads its own .env; point the inspection helpers at the same
# store so a seeded row and the gateway read the same database. The Compose port
# pair is the repository default (POSTGRES_PORT/REDIS_PORT in .env).
os.environ.setdefault(
    "DATABASE_URL",
    _setting(
        "DATABASE_URL",
        "postgresql+asyncpg://umbra:umbra-dev@localhost:55432/umbra",
    ),
)
os.environ.setdefault("REDIS_URL", _setting("REDIS_URL", "redis://localhost:56379/0"))
os.environ.setdefault("UMBRA_PHASE2_GATE_API_URL", "http://127.0.0.1:8000")
os.environ.setdefault("UMBRA_PHASE2_GATE_LOG_DIR", "/tmp/opencode/umbra-phase2-gate")

for _path in (str(REPO_ROOT), str(API_ROOT), str(GATE_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from tests.support import gate  # noqa: E402

GATE_ENABLED = os.environ.get("UMBRA_PHASE2_GATE") == "1"
API_URL = os.environ["UMBRA_PHASE2_GATE_API_URL"]
LOG_DIR = Path(os.environ["UMBRA_PHASE2_GATE_LOG_DIR"])
CLIENT_SCHEMA = REPO_ROOT / "packages" / "core" / "src" / "telemetry" / "schema.json"


def pytest_configure(config: pytest.Config) -> None:
    """Register the marker the gate modules carry."""
    config.addinivalue_line(
        "markers",
        "phase2_gate: Public Launch acceptance against the booted stack "
        "(requires UMBRA_PHASE2_GATE=1)",
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip the gate modules unless the operator opted into the booted run."""
    if GATE_ENABLED:
        return
    skip = pytest.mark.skip(
        "set UMBRA_PHASE2_GATE=1 with the Compose stack and the API booted to run "
        "the Phase 2 Public Launch gate"
    )
    for item in items:
        if GATE_DIR in Path(str(item.path)).parents:
            item.add_marker(skip)


# ---------------------------------------------------------------------------
# HTTP and store fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
async def gate_http() -> AsyncIterator[httpx.AsyncClient]:
    """An HTTP client bound to the operator's booted gateway."""
    client = gate.api_client()
    try:
        yield client
    finally:
        await client.aclose()


@pytest.fixture
async def gate_redis() -> AsyncIterator[Any]:
    """The gateway's Redis store with rate counters cleared for the scenario."""
    client = gate.redis_client()
    await gate.reset_rate_limits(client)
    try:
        yield client
    finally:
        await client.aclose()


@pytest.fixture
async def owned_emails() -> AsyncIterator[list[str]]:
    """Collect synthetic accounts and remove every row they created."""
    emails: list[str] = []
    try:
        yield emails
    finally:
        if emails:
            await gate.cleanup_owners(emails)


# ---------------------------------------------------------------------------
# Seeding
# ---------------------------------------------------------------------------


def _now() -> datetime:
    return datetime.now(UTC)


def version_snapshot(
    *, parameters: dict[str, Any], description: str, cost_cents: int
) -> dict[str, Any]:
    """Build the proposed ActionVersion the proposal path records."""
    return {
        "versionNumber": 1,
        "source": "proposed",
        "description": description,
        "parameters": parameters,
        "costCents": cost_cents,
        "createdAt": _now().isoformat().replace("+00:00", "Z"),
    }


async def create_owner_thread(
    http: httpx.AsyncClient,
    redis: Any,
    *,
    label: str,
    display_name: str | None = None,
) -> tuple[gate.Owner, dict[str, Any], str]:
    """Create an owner through the real routes and open an owner-shadow thread."""
    owner = await gate.create_owner(http, redis, label=label, display_name=display_name)
    shadow = (await http.get("/v1/shadows/me", headers=owner.headers)).json()
    response = await http.post(
        "/v1/threads", json={"kind": "owner_shadow"}, headers=owner.headers
    )
    assert response.status_code == 201, response.text
    return owner, shadow, response.json()["thread"]["id"]


async def allow_category(
    http: httpx.AsyncClient, owner: gate.Owner, category: str
) -> None:
    """Set one policy rule that allows an action category for the scenario."""
    response = await http.post(
        "/v1/policy-rules",
        json={"scopeType": "category", "actionCategory": category, "decision": "allow"},
        headers=owner.headers,
    )
    assert response.status_code == 201, response.text


async def seed_action(
    *,
    owner: gate.Owner,
    shadow_id: str,
    thread_id: str,
    category: str = "purchase",
    target_service: str = "stripe",
    status: str = "proposed",
    parameters: dict[str, Any] | None = None,
    cost_cents: int | None = None,
    risk_level: str = "medium",
    reversible: bool = False,
    external_reference: str | None = None,
    failure_reason: str | None = None,
    description: str = "Book the room",
) -> str:
    """Insert one Action row and return its identifier."""
    if parameters is None:
        parameters = {
            "merchant": "Gate Test",
            "amountCents": 6500,
            "currency": "USD",
        }
    if cost_cents is None:
        cost_cents = int(parameters.get("amountCents", 0))
    action_id = f"gate-{uuid.uuid4().hex[:24]}"
    versions = [
        version_snapshot(
            parameters=parameters, description=description, cost_cents=cost_cents
        )
    ]
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(gate.database_url())
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(
                    "INSERT INTO actions "
                    "(id, thread_id, actor_shadow_id, owner_user_id, category, "
                    "target_service, description, parameters, versions, risk_level, "
                    "status, reversible, cost_cents, external_reference, failure_reason, "
                    "idempotency_key, created_at) "
                    "VALUES (:id, :thread, :shadow, :owner, :category, :target, "
                    ":description, CAST(:parameters AS json), CAST(:versions AS json), "
                    ":risk, :status, :reversible, :cost, :external, :failure, :key, "
                    "CURRENT_TIMESTAMP)"
                ),
                {
                    "id": action_id,
                    "thread": thread_id,
                    "shadow": shadow_id,
                    "owner": owner.user["id"],
                    "category": category,
                    "target": target_service,
                    "description": description,
                    "parameters": json.dumps(parameters),
                    "versions": json.dumps(versions),
                    "risk": risk_level,
                    "status": status,
                    "reversible": reversible,
                    "cost": cost_cents,
                    "external": external_reference,
                    "failure": failure_reason,
                    "key": f"gate-key-{action_id}",
                },
            )
    finally:
        await engine.dispose()
    return action_id


async def seed_approval(
    *,
    owner: gate.Owner,
    action_id: str,
    expires_in: timedelta | None = timedelta(days=1),
    status: str = "pending",
) -> str:
    """Insert one Approval row for a seeded action."""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    approval_id = f"gate-{uuid.uuid4().hex[:24]}"
    engine = create_async_engine(gate.database_url())
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(
                    "INSERT INTO approvals "
                    "(id, action_id, owner_user_id, status, expires_at, created_at, "
                    "decided_at) "
                    "VALUES (:id, :action, :owner, :status, :expires, CURRENT_TIMESTAMP, "
                    ":decided)"
                ),
                {
                    "id": approval_id,
                    "action": action_id,
                    "owner": owner.user["id"],
                    "status": status,
                    "expires": _now() + (expires_in or timedelta(0)),
                    "decided": (
                        _now() if status in ("approved", "denied") else None
                    ),
                },
            )
    finally:
        await engine.dispose()
    return approval_id


async def seed_connection(
    *,
    owner: gate.Owner,
    provider: str = "stripe",
    scopes: str = "stripe.payment_method.read stripe.charge stripe.refund",
    status: str = "active",
    token_ref: str | None = "vault-reference-gate",
) -> str:
    """Insert one Connection row and return its identifier."""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    connection_id = f"gate-{uuid.uuid4().hex[:24]}"
    engine = create_async_engine(gate.database_url())
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(
                    "INSERT INTO connections "
                    "(id, user_id, provider, scopes, status, token_ref, connected_at) "
                    "VALUES (:id, :owner, :provider, :scopes, :status, :token, "
                    "CURRENT_TIMESTAMP)"
                ),
                {
                    "id": connection_id,
                    "owner": owner.user["id"],
                    "provider": provider,
                    "scopes": scopes,
                    "status": status,
                    "token": token_ref,
                },
            )
    finally:
        await engine.dispose()
    return connection_id


async def connection_row(connection_id: str) -> dict[str, Any] | None:
    """Read one connection row straight from PostgreSQL."""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(gate.database_url())
    try:
        async with engine.connect() as connection:
            row = (
                await connection.execute(
                    text(
                        "SELECT status, token_ref, revoked_at FROM connections "
                        "WHERE id = :id"
                    ),
                    {"id": connection_id},
                )
            ).mappings().first()
            return dict(row) if row is not None else None
    finally:
        await engine.dispose()


# ---------------------------------------------------------------------------
# A loopback API over a C-006 stub connector
# ---------------------------------------------------------------------------


def _free_port() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def _wait_for(url: str, *, timeout: float = 60.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            response = httpx.get(url, timeout=2.0)
            if response.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    raise TimeoutError(f"{url} did not become healthy")


@dataclass
class LiveStack:
    """The gate's own gateway over a loopback connector stub."""

    api_url: str
    stub_url: str
    log_path: Path
    api_log: Path
    stub_log: Path
    api_process: subprocess.Popen[bytes]
    stub_process: subprocess.Popen[bytes]

    def client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self.api_url, timeout=30.0)

    def reset_stub(self) -> None:
        response = httpx.post(
            f"{self.stub_url}/__control__",
            json={"execute": "executed", "undo": "undone", "event": None},
            timeout=5.0,
        )
        assert response.status_code == 200, response.text

    def control(self, **state: Any) -> None:
        response = httpx.post(
            f"{self.stub_url}/__control__", json=state, timeout=5.0
        )
        assert response.status_code == 200, response.text


@pytest.fixture
async def stack_http(live_stack: LiveStack) -> AsyncIterator[httpx.AsyncClient]:
    """A client bound to the gate's own current-code gateway."""
    client = live_stack.client()
    try:
        yield client
    finally:
        await client.aclose()


@pytest.fixture(scope="session")
def live_stack() -> Iterator[LiveStack]:
    """Boot the gateway against a local C-006 stub (no live provider is reached)."""
    if not GATE_ENABLED:  # pragma: no cover - collection hook skips first
        pytest.skip("the Phase 2 gate is not enabled")
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stub_port = _free_port()
    api_port = _free_port()
    stub_url = f"http://127.0.0.1:{stub_port}"
    api_url = f"http://127.0.0.1:{api_port}"
    stub_log = LOG_DIR / "connector-stub.log"
    api_log = LOG_DIR / "api.log"
    environment = os.environ.copy()
    environment.update(
        {
            "PYTHONPATH": str(GATE_DIR)
            + (os.pathsep + environment["PYTHONPATH"] if environment.get("PYTHONPATH") else ""),
            "DATABASE_URL": gate.database_url(),
            "REDIS_URL": gate.REDIS_URL,
            "CONNECTOR_SERVICE_URL": stub_url,
            "CONNECTOR_SERVICE_TIMEOUT_SECONDS": "5",
            "ENVIRONMENT": "test",
            "BUILD_VERSION": "phase2-gate",
            "LOG_LEVEL": "INFO",
        }
    )
    stub_process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "connector_stub:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(stub_port),
            "--log-level",
            "warning",
        ],
        cwd=str(GATE_DIR),
        env=environment,
        stdout=stub_log.open("wb"),
        stderr=subprocess.STDOUT,
    )
    api_process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--app-dir",
            str(API_ROOT),
            "--host",
            "127.0.0.1",
            "--port",
            str(api_port),
        ],
        cwd=str(REPO_ROOT),
        env=environment,
        stdout=api_log.open("wb"),
        stderr=subprocess.STDOUT,
    )
    stack = LiveStack(
        api_url=api_url,
        stub_url=stub_url,
        log_path=api_log,
        api_log=api_log,
        stub_log=stub_log,
        api_process=api_process,
        stub_process=stub_process,
    )
    try:
        _wait_for(f"{stub_url}/health")
        _wait_for(f"{api_url}/health")
        yield stack
    finally:
        for process in (api_process, stub_process):
            process.terminate()
        for process in (api_process, stub_process):
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()


# ---------------------------------------------------------------------------
# Recorded analytics
# ---------------------------------------------------------------------------


def event_log_size(path: Path) -> int:
    return gate.event_log_size(path)


def read_events(path: Path, *, start: int = 0) -> list[dict[str, Any]]:
    return gate.read_api_events(path, start=start)


async def wait_for_events(
    path: Path, predicate, *, start: int = 0, timeout: float = 10.0
) -> list[dict[str, Any]]:
    return await gate.wait_for_events(predicate, timeout=timeout, path=path, start=start)


def client_schema() -> dict[str, Any]:
    return json.loads(CLIENT_SCHEMA.read_text(encoding="utf-8"))


__all__ = [
    "API_URL",
    "CLIENT_SCHEMA",
    "GATE_DIR",
    "REPO_ROOT",
    "LiveStack",
    "allow_category",
    "client_schema",
    "connection_row",
    "create_owner_thread",
    "event_log_size",
    "gate",
    "live_stack",
    "read_events",
    "seed_action",
    "seed_approval",
    "seed_connection",
    "stack_http",
    "version_snapshot",
    "wait_for_events",
]
