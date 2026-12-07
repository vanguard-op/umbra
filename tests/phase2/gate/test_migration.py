"""Action-parameter and approval-binding migration conformance (FEAT-006..FEAT-008).

The Alembic chain is the deployed schema. These checks reflect the booted
PostgreSQL and assert the Public Launch model is present: category parameters,
immutable versions, the failure reason, the authenticating and Stripe values,
and the single-use approval shape. NFR-039's card-data boundary is checked by
refusing any card-like column on the API's tables.
"""

from __future__ import annotations

import asyncio

import pytest
from conftest import API_ROOT, gate
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import create_async_engine

pytestmark = pytest.mark.phase2_gate


async def _columns(table: str) -> dict[str, dict[str, object]]:
    engine = create_async_engine(gate.database_url())
    try:
        async with engine.connect() as connection:
            def reflect(sync_connection):
                inspector = inspect(sync_connection)
                return {
                    column["name"]: {
                        "nullable": column["nullable"],
                        "type": str(column["type"]),
                    }
                    for column in inspector.get_columns(table)
                }

            return await connection.run_sync(reflect)
    finally:
        await engine.dispose()


async def _constraint(name: str) -> str:
    engine = create_async_engine(gate.database_url())
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = :name"),
                {"name": name},
            )
            row = result.first()
            assert row is not None, f"constraint {name} is missing"
            return row[0]
    finally:
        await engine.dispose()


def test_the_migration_head_is_deployed() -> None:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    config = Config(str(API_ROOT / "alembic.ini"))
    script = ScriptDirectory.from_config(config)
    head = script.get_current_head()
    assert head == "0019_connection_stripe_provider", head

    by_revision = {revision.revision: revision for revision in script.walk_revisions()}
    assert by_revision["0017_action_plan_versions"].down_revision == "0016_connections"
    assert (
        by_revision["0018_action_failure_reason"].down_revision
        == "0017_action_plan_versions"
    )
    assert (
        by_revision["0019_connection_stripe_provider"].down_revision
        == "0018_action_failure_reason"
    )

    async def deployed() -> list[str]:
        engine = create_async_engine(gate.database_url())
        try:
            async with engine.connect() as connection:
                result = await connection.execute(text("SELECT version_num FROM alembic_version"))
                return [row[0] for row in result]
        finally:
            await engine.dispose()

    assert asyncio.run(deployed()) == [head]


async def test_actions_carry_parameters_versions_and_failure_reason() -> None:
    columns = await _columns("actions")
    assert "parameters" in columns and columns["parameters"]["nullable"] is False
    assert "versions" in columns and columns["versions"]["nullable"] is False
    assert "failure_reason" in columns and columns["failure_reason"]["nullable"] is True
    assert "external_reference" in columns
    assert "cost_cents" in columns
    assert "idempotency_key" in columns


async def test_every_action_carries_at_least_its_proposed_version() -> None:
    engine = create_async_engine(gate.database_url())
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text(
                    "SELECT count(*) FROM actions WHERE parameters IS NULL "
                    "OR versions IS NULL OR json_array_length(versions) = 0"
                )
            )
            assert result.scalar_one() == 0
            result = await connection.execute(
                text(
                    "SELECT count(*) FROM actions WHERE "
                    "versions -> -1 ->> 'source' NOT IN ('proposed', 'approved') "
                    "OR versions -> -1 ->> 'versionNumber' IS NULL"
                )
            )
            assert result.scalar_one() == 0
    finally:
        await engine.dispose()


async def test_action_status_and_target_constraints_include_public_launch_values() -> None:
    status = await _constraint("ck_actions_action_status")
    for value in ("authenticating", "proposed", "executed", "failed", "undone", "cancelled"):
        assert value in status, f"{value} is not an allowed action status"
    target = await _constraint("ck_actions_target_service")
    assert "stripe" in target
    assert "none" in target


async def test_the_connection_provider_constraint_accepts_stripe() -> None:
    """C-001 revision 10 adds Stripe as a Connection.provider; the table must allow it."""
    constraint = await _constraint("ck_connections_connection_provider")
    assert "'stripe'" in constraint, constraint


async def test_approval_is_single_use_and_bound_to_one_action() -> None:
    columns = await _columns("approvals")
    assert set(columns) >= {
        "id",
        "action_id",
        "owner_user_id",
        "status",
        "note",
        "created_at",
        "expires_at",
        "decided_at",
    }
    constraint = await _constraint("ck_approvals_decision_matches_status")
    assert "decided_at IS NULL" in constraint
    assert "decided_at IS NOT NULL" in constraint

    engine = create_async_engine(gate.database_url())
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text(
                    "SELECT indexdef FROM pg_indexes "
                    "WHERE tablename = 'approvals' AND indexdef ILIKE '%(action_id)%'"
                )
            )
            definitions = " ".join(row[0] for row in result)
            assert "UNIQUE" in definitions.upper(), definitions
    finally:
        await engine.dispose()


async def test_no_card_or_token_data_is_stored_by_the_api() -> None:
    """NFR-039: card data never reaches Umbra; only the opaque vault reference is stored."""
    forbidden = ("card", "cvc", "cvv", "pan", "credit_line", "token")
    engine = create_async_engine(gate.database_url())
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text(
                    "SELECT table_name, column_name FROM information_schema.columns "
                    "WHERE table_schema = 'public' "
                    "AND table_name IN ('connections', 'actions', 'approvals')"
                )
            )
            columns = [(row[0], row[1]) for row in result]
    finally:
        await engine.dispose()

    offenders = [
        (table, column)
        for table, column in columns
        if column.lower() != "token_ref"
        and any(part in column.lower() for part in forbidden)
    ]
    assert offenders == [], f"card-like columns on API tables: {offenders}"
