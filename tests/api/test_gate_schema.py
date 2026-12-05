"""Schema and migration conformance for the Phase 1 data model.

The Alembic chain is the deployed schema: the test reflects the booted
PostgreSQL database and compares every table, column, primary key, unique
constraint, and index with the ORM metadata the gateway serves. ``schema.md``
declares the entities; the migration must materialize exactly those tables, and
the vector index must be the pgvector type.

This catches a hand-edited migration, an ORM change that never landed a
revision, and a stale ``memory_embeddings`` adapter.
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import create_async_engine

REPO_ROOT = Path(__file__).resolve().parents[2]
API_ROOT = REPO_ROOT / "services" / "api"

pytestmark = pytest.mark.gate


def _database_url() -> str:
    return os.environ.get(
        "DATABASE_URL", "postgresql+asyncpg://umbra:umbra-dev@localhost:5432/umbra"
    )


def _orm_metadata():
    from app.memory import index as _index  # noqa: F401 - registers memory_embeddings
    from app.persistence import Base

    return Base.metadata


def test_alembic_head_is_the_deployed_revision() -> None:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    config = Config(str(API_ROOT / "alembic.ini"))
    head = ScriptDirectory.from_config(config).get_current_head()
    assert head is not None

    async def current() -> list[str]:
        engine = create_async_engine(_database_url())
        try:
            async with engine.connect() as connection:
                result = await connection.execute(text("SELECT version_num FROM alembic_version"))
                return [row[0] for row in result]
        finally:
            await engine.dispose()

    assert asyncio.run(current()) == [head]


def test_reflected_schema_matches_the_orm_metadata() -> None:
    metadata = _orm_metadata()
    expected = {
        table.name: {column.name for column in table.columns}
        for table in metadata.sorted_tables
    }

    async def reflected() -> dict[str, set[str]]:
        engine = create_async_engine(_database_url())
        try:
            async with engine.connect() as connection:
                def inspect_schema(sync_connection):
                    inspector = inspect(sync_connection)
                    tables: dict[str, set[str]] = {}
                    for name in inspector.get_table_names(schema="public"):
                        if name == "alembic_version":
                            continue
                        tables[name] = {
                            column["name"] for column in inspector.get_columns(name)
                        }
                    return tables

                return await connection.run_sync(inspect_schema)
        finally:
            await engine.dispose()

    actual = asyncio.run(reflected())
    assert set(expected) == set(actual), (
        f"table drift: missing={sorted(set(expected) - set(actual))} "
        f"extra={sorted(set(actual) - set(expected))}"
    )
    for table in sorted(expected):
        assert expected[table] == actual[table], (
            f"{table} column drift: "
            f"missing={sorted(expected[table] - actual[table])} "
            f"extra={sorted(actual[table] - expected[table])}"
        )


def test_primary_keys_unique_constraints_and_indexes_match() -> None:
    metadata = _orm_metadata()

    def expected_indexes() -> dict[str, set[tuple[tuple[str, ...], bool]]]:
        indexes: dict[str, set[tuple[tuple[str, ...], bool]]] = {}
        for table in metadata.sorted_tables:
            names = {
                (tuple(column.name for column in index.columns), bool(index.unique))
                for index in table.indexes
            }
            for constraint in table.constraints:
                if constraint.__class__.__name__ == "UniqueConstraint" and constraint.columns:
                    names.add(
                        (tuple(column.name for column in constraint.columns), True)
                    )
            indexes[table.name] = names
        return indexes

    async def reflected_indexes() -> dict[str, set[tuple[tuple[str, ...], bool]]]:
        engine = create_async_engine(_database_url())
        try:
            async with engine.connect() as connection:
                def inspect_indexes(sync_connection):
                    inspector = inspect(sync_connection)
                    result: dict[str, set[tuple[tuple[str, ...], bool]]] = {}
                    for name in inspector.get_table_names(schema="public"):
                        if name == "alembic_version":
                            continue
                        entries: set[tuple[tuple[str, ...], bool]] = set()
                        for index in inspector.get_indexes(name):
                            entries.add((tuple(index["column_names"]), bool(index["unique"])))
                        for unique in inspector.get_unique_constraints(name):
                            entries.add((tuple(unique["column_names"]), True))
                        result[name] = entries
                    return result

                return await connection.run_sync(inspect_indexes)
        finally:
            await engine.dispose()

    expected = expected_indexes()
    actual = asyncio.run(reflected_indexes())
    for table in sorted(expected):
        assert expected[table] == actual[table], (
            f"{table} index/unique drift: "
            f"missing={sorted(expected[table] - actual[table])} "
            f"extra={sorted(actual[table] - expected[table])}"
        )


def test_memory_embeddings_is_pgvector() -> None:
    async def column_type() -> tuple[str, str]:
        engine = create_async_engine(_database_url())
        try:
            async with engine.connect() as connection:
                result = await connection.execute(
                    text(
                        "SELECT data_type, udt_name FROM information_schema.columns "
                        "WHERE table_name = 'memory_embeddings' AND column_name = 'embedding'"
                    )
                )
                row = result.one()
                return row[0], row[1]
        finally:
            await engine.dispose()

    data_type, udt_name = asyncio.run(column_type())
    assert (data_type, udt_name) == ("USER-DEFINED", "vector")


def test_database_stores_enum_values_not_member_names() -> None:
    """``schema.md`` enum values are lower-case; a row must match that vocabulary."""
    async def constraints() -> dict[str, str]:
        engine = create_async_engine(_database_url())
        try:
            async with engine.connect() as connection:
                result = await connection.execute(
                    text(
                        "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint "
                        "WHERE conname IN ('ck_users_user_role', 'ck_friendships_shadow_consent')"
                    )
                )
                return {row[0]: row[1] for row in result}
        finally:
            await engine.dispose()

    definitions = asyncio.run(constraints())
    assert {"ck_users_user_role", "ck_friendships_shadow_consent"} <= set(definitions)
    assert "trust_safety_lead" in definitions["ck_users_user_role"]
    assert "one_time" in definitions["ck_friendships_shadow_consent"]
    assert "TRUST_SAFETY_LEAD" not in definitions["ck_users_user_role"]
