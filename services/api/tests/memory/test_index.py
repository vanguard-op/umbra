"""Vector index behavior: ranking, filtering, removal, and dialect selection."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.memory.index import (
    MemoryIndexError,
    PgVectorMemoryIndex,
    SqliteMemoryIndex,
    build_memory_index,
    memory_embeddings,
)
from app.persistence.models.enums import MemoryKind


async def _migrate_index_schema(engine: AsyncEngine) -> None:
    """Create the Alembic-owned index table for a throwaway database."""
    async with engine.begin() as connection:
        await connection.run_sync(memory_embeddings.create)


async def test_sqlite_index_ranks_filters_and_removes(tmp_path: Path) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'index.sqlite3'}")
    index = SqliteMemoryIndex(engine)
    try:
        await _migrate_index_schema(engine)
        await index.upsert(
            memory_id="mem-morning",
            shadow_id="shadow-1",
            kind=MemoryKind.PREFERENCE,
            vector=[1.0, 0.0, 0.0],
        )
        await index.upsert(
            memory_id="mem-evening",
            shadow_id="shadow-1",
            kind=MemoryKind.PREFERENCE,
            vector=[0.0, 1.0, 0.0],
        )
        await index.upsert(
            memory_id="mem-boundary",
            shadow_id="shadow-1",
            kind=MemoryKind.BOUNDARY,
            vector=[1.0, 0.0, 0.0],
        )
        await index.upsert(
            memory_id="mem-other",
            shadow_id="shadow-2",
            kind=MemoryKind.PREFERENCE,
            vector=[1.0, 0.0, 0.0],
        )

        ranked = await index.search(
            shadow_id="shadow-1",
            vector=[1.0, 0.0, 0.0],
            kinds=None,
            limit=3,
        )
        filtered = await index.search(
            shadow_id="shadow-1",
            vector=[1.0, 0.0, 0.0],
            kinds=[MemoryKind.BOUNDARY],
            limit=3,
        )

        assert [hit.memory_id for hit in ranked] == [
            "mem-boundary",
            "mem-morning",
            "mem-evening",
        ]
        assert ranked[0].similarity == 1.0
        assert [hit.memory_id for hit in filtered] == ["mem-boundary"]

        await index.remove("mem-boundary")
        after_removal = await index.search(
            shadow_id="shadow-1",
            vector=[1.0, 0.0, 0.0],
            kinds=None,
            limit=3,
        )
        assert "mem-boundary" not in {hit.memory_id for hit in after_removal}
    finally:
        await engine.dispose()


async def test_an_empty_vector_is_rejected(tmp_path: Path) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'index.sqlite3'}")
    index = SqliteMemoryIndex(engine)
    try:
        await _migrate_index_schema(engine)
        with pytest.raises(MemoryIndexError):
            await index.upsert(
                memory_id="mem-1",
                shadow_id="shadow-1",
                kind=MemoryKind.FACT,
                vector=[],
            )
    finally:
        await engine.dispose()


async def test_the_index_does_not_create_its_schema_at_runtime(tmp_path: Path) -> None:
    """A migrated store is a precondition; the adapter never issues DDL."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'index.sqlite3'}")
    index = SqliteMemoryIndex(engine)
    try:
        with pytest.raises(MemoryIndexError):
            await index.search(
                shadow_id="shadow-1",
                vector=[1.0, 0.0, 0.0],
                kinds=None,
                limit=1,
            )
        async with engine.connect() as connection:
            tables = await connection.run_sync(
                lambda sync: set(inspect(sync).get_table_names())
            )
        assert "memory_embeddings" not in tables
    finally:
        await engine.dispose()


async def test_postgres_engines_get_the_pgvector_index() -> None:
    engine = create_async_engine("postgresql+asyncpg://umbra:umbra@localhost:5432/umbra")
    try:
        index = build_memory_index(engine, dimensions=1536)
        assert isinstance(index, PgVectorMemoryIndex)
    finally:
        # No connection was opened, but dispose keeps the test process clean.
        await engine.dispose()
