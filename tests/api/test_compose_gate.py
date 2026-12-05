"""Foundation acceptance against the real Compose data stack.

These checks exercise the delivered gateway over HTTP with the PostgreSQL and
Redis instances ``docker compose up -d`` starts — not an in-memory substitute —
and round-trip the Alembic chain against that database. They are gated on
``UMBRA_GATE_INTEGRATION=1`` because the ordinary workspace test run collects
this directory without the stack; the phase gate sets the variable and the
Compose URLs for the run.
"""

from __future__ import annotations

import asyncio
import logging
import os

import pytest

if os.environ.get("UMBRA_GATE_INTEGRATION") != "1":
    pytest.skip(
        "set UMBRA_GATE_INTEGRATION=1 with docker compose up -d and DATABASE_URL/REDIS_URL "
        "pointing at it to run the Compose acceptance checks",
        allow_module_level=True,
    )

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import command
from app.main import create_app
from app.settings import Settings

API_ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "services", "api")
API_ROOT = os.path.abspath(API_ROOT)


@pytest.fixture(scope="module")
def settings() -> Settings:
    return Settings(_env_file=None)


async def _scalar(url: str, statement: str, parameters: dict[str, object] | None = None):
    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            result = await connection.execute(text(statement), parameters or {})
            return result.scalars().all()
    finally:
        await engine.dispose()


def _metadata_tables(url: str) -> list[str]:
    async def inspect() -> list[str]:
        engine = create_async_engine(url)
        try:
            async with engine.connect() as connection:
                result = await connection.execute(
                    text(
                        "SELECT tablename FROM pg_tables "
                        "WHERE schemaname = 'public' ORDER BY tablename"
                    )
                )
                return [row[0] for row in result]
        finally:
            await engine.dispose()

    return asyncio.run(inspect())


def test_health_reports_the_compose_database_reachable(settings: Settings) -> None:
    app = create_app(settings)

    with TestClient(app) as client:
        response = client.get(
            "/health",
            headers={"X-Request-ID": "gate-health", "X-Correlation-ID": "gate-health"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "reachable",
        "version": settings.build_version,
    }
    assert response.headers["x-correlation-id"] == "gate-health"
    assert response.headers["x-request-id"] == "gate-health"


def test_vector_extension_is_available(settings: Settings) -> None:
    extensions = asyncio.run(
        _scalar(
            settings.database_url.get_secret_value(),
            "SELECT extname FROM pg_extension WHERE extname = 'vector'",
        )
    )

    assert extensions == ["vector"]


def test_unknown_route_returns_contract_problem_details(settings: Settings) -> None:
    app = create_app(settings)

    with TestClient(app) as client:
        response = client.get(
            "/v1/does-not-exist?email=owner@example.com",
            headers={"X-Correlation-ID": "gate-problem"},
        )

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert set(body) == {
        "type",
        "title",
        "status",
        "detail",
        "instance",
        "correlationId",
    }
    assert body["status"] == 404
    assert body["instance"] == "/v1/does-not-exist"
    assert body["correlationId"] == "gate-problem"
    assert "owner@example.com" not in response.text


def test_access_log_redacts_the_query_string(
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger="app.request")
    app = create_app(settings)

    # No lifespan here: the route never reaches the database, so this check needs
    # neither the engine nor the session store the lifespan opens.
    client = TestClient(app)
    try:
        client.get(
            "/v1/does-not-exist?email=owner@example.com&token=access-token-value",
            headers={"Authorization": "Bearer access-token-value"},
        )
    finally:
        client.close()

    records = [record for record in caplog.records if record.name == "app.request"]
    assert records, "no access record was emitted"
    record = records[-1]
    assert record.path == "/v1/does-not-exist"
    serialized = repr(record.__dict__)
    assert "owner@example.com" not in serialized
    assert "access-token-value" not in serialized


def test_alembic_chain_round_trips_up_and_down(settings: Settings) -> None:
    config = Config(os.path.join(API_ROOT, "alembic.ini"))
    url = settings.database_url.get_secret_value()
    # Read the head from the migration chain so the assertion tracks the phase's
    # latest revision instead of breaking whenever a new one lands.
    head = ScriptDirectory.from_config(config).get_current_head()
    assert head is not None

    command.upgrade(config, "head")
    revisions = asyncio.run(_scalar(url, "SELECT version_num FROM alembic_version"))
    assert revisions == [head]

    try:
        command.downgrade(config, "base")
        revisions = asyncio.run(_scalar(url, "SELECT version_num FROM alembic_version"))
        assert revisions == []

        # Every migration reverses cleanly; only Alembic's own bookkeeping table remains.
        assert _metadata_tables(url) == ["alembic_version"]
    finally:
        # Restore the schema for the rest of the gate suite and the booted API.
        # A downgrade leaves the database unusable, and the round-trip test is not
        # the last consumer of the stack.
        command.upgrade(config, "head")
