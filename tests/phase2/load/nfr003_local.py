"""Local NFR-003 attempt at 2x with a seeded connector grant (#373; NFR-003).

Seeds 100 synthetic owners, gives each an active Google grant in both stores the
API and the connector read, stores one opaque vault reference in the local vault
stub, seeds the scheduled approvals the measured window needs, and drives the
approve-to-execution path through the real gateway and connector. The connector
runs with a local Google transport (no live provider). Writes a load report.
"""

from __future__ import annotations

import asyncio
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

_REPO_ROOT = Path(__file__).resolve().parents[3]
if __package__ in {None, ""} and str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tests.performance.load_harness.accounts import synthetic_email  # noqa: E402
from tests.performance.load_harness.api import HttpLoadApi  # noqa: E402
from tests.performance.load_harness.profile import NFR_003  # noqa: E402
from tests.performance.load_harness.report import (  # noqa: E402
    HARNESS_VERSION,
    Environment,
    LoadReport,
)
from tests.performance.load_harness.scenarios import run_action_scenario  # noqa: E402
from tests.performance.load_harness.seed import (  # noqa: E402
    add_api_to_path,
    cleanup,
    seed_accounts,
    seed_approvals,
    seed_connections,
)

add_api_to_path()

RUN_ID = os.environ.get("NFR003_RUN_ID", "local-nfr003-20261207")
DURATION_SECONDS = float(os.environ.get("NFR003_DURATION_SECONDS", "60"))
ACCOUNT_TARGET = int(os.environ.get("NFR003_ACCOUNTS", "100"))
VAULT_URL = os.environ.get("LOCAL_VAULT_URL", "http://127.0.0.1:9091")
SCOPES = "https://www.googleapis.com/auth/calendar.events"
PROVIDER = "google"


async def _store_vault_secret() -> str:
    payload = {
        "ownerUserId": "load-harness",
        "provider": PROVIDER,
        "token": {
            "accessToken": "local-access-token",
            "refreshToken": "local-refresh-token",
            "expiresAt": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
            "scopes": [SCOPES],
            "tokenType": "Bearer",
        },
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(f"{VAULT_URL}/v1/secrets", json=payload)
        response.raise_for_status()
        reference = response.json().get("reference")
        if not isinstance(reference, str) or not reference:
            raise RuntimeError("the local vault returned no reference")
        return reference


async def _delete_vault_secret(reference: str) -> None:
    async with httpx.AsyncClient(timeout=10.0) as client:
        await client.delete(f"{VAULT_URL}/v1/secrets/{reference}")


async def _api_connection_ids(database_url: str, user_ids: list[str]) -> dict[str, str]:
    from sqlalchemy import text

    from app.persistence.database import Database

    database = Database(database_url)
    try:
        async with database.session() as session:
            result = await session.execute(
                text(
                    "select id, user_id from connections "
                    "where user_id = any(:ids) and provider = 'google' and status = 'active'"
                ),
                {"ids": user_ids},
            )
            return {row[1]: row[0] for row in result}
    finally:
        await database.dispose()


async def _seed_connector_connections(
    database_url: str, ids_by_user: dict[str, str], token_ref: str
) -> None:
    from sqlalchemy import text

    from app.persistence.database import Database

    database = Database(database_url)
    now = datetime.now(UTC)
    try:
        async with database.unit_of_work() as uow:
            for user_id, connection_id in ids_by_user.items():
                await uow.session.execute(
                    text(
                        "insert into connector_connections "
                        "(id, user_id, provider, scopes, status, token_ref, "
                        "connected_at, revoked_at) "
                        "values (:id, :user_id, 'google', :scopes, 'active', :token_ref, :at, null)"
                    ),
                    {
                        "id": connection_id,
                        "user_id": user_id,
                        "scopes": SCOPES,
                        "token_ref": token_ref,
                        "at": now,
                    },
                )
    finally:
        await database.dispose()


async def _delete_connector_connections(database_url: str, user_ids: list[str]) -> None:
    from sqlalchemy import text

    from app.persistence.database import Database

    database = Database(database_url)
    try:
        async with database.unit_of_work() as uow:
            await uow.session.execute(
                text("delete from connector_connections where user_id = any(:ids)"),
                {"ids": user_ids},
            )
    finally:
        await database.dispose()


async def main() -> int:
    base_url = os.environ.get("UMBRA_LOAD_BASE_URL", "http://127.0.0.1:8000")
    database_url = os.environ["DATABASE_URL"]
    connector_database_url = os.environ.get("CONNECTOR_DATABASE_URL", database_url)
    redis_url = os.environ["REDIS_URL"]
    api = HttpLoadApi(base_url, timeout_seconds=60.0, max_connections=400)
    accounts = []
    user_ids: list[str] = []
    token_ref = ""
    started = datetime.now(UTC)
    try:
        token_ref = await _store_vault_secret()
        accounts = await seed_accounts(
            database_url=database_url,
            redis_url=redis_url,
            count=ACCOUNT_TARGET,
            run_id=RUN_ID,
        )
        user_ids = [account.user_id for account in accounts]
        await seed_connections(
            database_url=database_url,
            accounts=accounts,
            provider=PROVIDER,
            scopes=SCOPES,
            token_ref=token_ref,
        )
        ids_by_user = await _api_connection_ids(database_url, user_ids)
        if len(ids_by_user) != len(accounts):
            raise RuntimeError(
                f"seeded {len(ids_by_user)} API grants for {len(accounts)} owners"
            )
        await _seed_connector_connections(connector_database_url, ids_by_user, token_ref)

        workload = NFR_003.workload(scale=2, duration_seconds=DURATION_SECONDS)
        parameters = {
            "title": f"Load run {RUN_ID}",
            "startsAt": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
            "endsAt": (datetime.now(UTC) + timedelta(days=1, hours=1)).isoformat(),
            "participants": [f"load.recipient@{synthetic_email(RUN_ID, 0).split('@')[1]}"],
        }
        approvals = await seed_approvals(
            database_url=database_url,
            accounts=accounts,
            count=workload.planned_operations,
            run_id=RUN_ID,
            parameters=parameters,
            concurrency=16,
        )
        result = await run_action_scenario(
            api=api,
            approvals=approvals,
            workload=workload,
            run_id=RUN_ID,
            poll_interval=0.5,
        )
        finished = datetime.now(UTC)
        health = await api.get_health()
        payload = health.payload if isinstance(health.payload, dict) else {}
        report = LoadReport(
            run_id=RUN_ID,
            environment=Environment(
                label="development",
                base_url=base_url,
                build_version=str(payload.get("version", "unknown")),
                git_sha=os.environ.get("GITHUB_SHA"),
                account_source="synthetic-seed+local-connector-stub",
                accounts=len(accounts),
                poll_interval_seconds=0.5,
                started_at=started,
                finished_at=finished,
                scale=2,
                duration_seconds=DURATION_SECONDS,
            ),
            results=[result],
            notes={
                "harnessVersion": HARNESS_VERSION,
                "connectionProvider": PROVIDER,
                "connectorProviderStub": "local httpx transport for www.googleapis.com",
                "vaultStub": VAULT_URL,
                "reportKind": "local NFR-003 attempt at 2x; not a staging claim",
            },
        )
        path = Path(
            os.environ.get("UMBRA_LOAD_REPORT_DIR", "/tmp/opencode/umbra-load")
        ) / "nfr003"
        json_path, markdown_path = report.write(path)
        print(report.as_markdown())
        print(f"wrote {json_path} and {markdown_path}")
        return 0 if report.passed else 1
    finally:
        if accounts:
            await _delete_connector_connections(connector_database_url, user_ids)
            await cleanup(database_url=database_url, redis_url=redis_url, accounts=accounts)
        try:
            if token_ref:
                await _delete_vault_secret(token_ref)
        except Exception:
            pass
        await api.aclose()


raise SystemExit(asyncio.run(main()))
