"""Vector index behavior: ranking, filtering, removal, and dialect selection."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from app.memory.index import (
    MemoryIndexError,
    PgVectorMemoryIndex,
    SqliteMemoryIndex,
    build_memory_index,
)
from app.persistence.models.enums import MemoryKind


async def test_sqlite_index_ranks_filters_and_removes(tmp_path: Path) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'index.sqlite3'}")
    index = SqliteMemoryIndex(engine)
    try:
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
        with pytest.raises(MemoryIndexError):
            await index.upsert(
                memory_id="mem-1",
                shadow_id="shadow-1",
                kind=MemoryKind.FACT,
                vector=[],
            )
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
