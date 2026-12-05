"""The memory vector index (FEAT-002, NFR-032; ``docs/Umbra/architecture.md``).

The index is a separate store from the relational tables: it maps a memory
identifier to its embedding and never holds the remembered statement. A memory's
lifecycle stays in ``shadow_memories``; the index is consulted only after the
relational store has filtered to active memories, so a deleted or corrected
memory is excluded from retrieval immediately even if its vector still exists
(C-001 guarantee).

PostgreSQL stores vectors in pgvector and ranks with the cosine-distance
operator. SQLite, used by the unit suite and by a local fallback, stores the
same vectors as JSON text and computes cosine similarity in Python. Creating the
index table is idempotent and lazy: the table is not part of the relational
schema spine and no migration owns it.
"""

from __future__ import annotations

import asyncio
import json
import math
from dataclasses import dataclass
from datetime import UTC
from typing import Protocol

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.persistence.models._common import utcnow
from app.persistence.models.enums import MemoryKind

_JSON_TABLE = """
CREATE TABLE IF NOT EXISTS memory_embeddings (
    memory_id VARCHAR(36) PRIMARY KEY,
    shadow_id VARCHAR(36) NOT NULL,
    kind VARCHAR(32) NOT NULL,
    embedding TEXT NOT NULL,
    created_at VARCHAR(40) NOT NULL
)
"""

_JSON_INDEX = """
CREATE INDEX IF NOT EXISTS ix_memory_embeddings_shadow
    ON memory_embeddings (shadow_id)
"""


class MemoryIndexError(Exception):
    """The vector index could not be read or written."""


@dataclass(frozen=True)
class IndexHit:
    """One nearest-neighbour result."""

    memory_id: str
    similarity: float


class MemoryIndex(Protocol):
    """The persistence operations retrieval and confirmation need."""

    async def upsert(
        self,
        *,
        memory_id: str,
        shadow_id: str,
        kind: MemoryKind,
        vector: list[float],
    ) -> None: ...

    async def remove(self, memory_id: str) -> None: ...

    async def search(
        self,
        *,
        shadow_id: str,
        vector: list[float],
        kinds: list[MemoryKind] | None,
        limit: int,
    ) -> list[IndexHit]: ...


def _cosine(left: list[float], right: list[float]) -> float:
    """Return cosine similarity in ``[0, 1]``; invalid or empty vectors score 0."""
    if not left or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (left_norm * right_norm)))


def _normalized(vector: list[float]) -> list[float] | None:
    if not vector or not all(isinstance(value, (int, float)) for value in vector):
        return None
    values = [float(value) for value in vector]
    if not all(math.isfinite(value) for value in values):
        return None
    return values


class SqliteMemoryIndex:
    """Vector index stored as JSON text, ranked in Python.

    SQLite has no vector type. The same table shape works on any dialect without
    pgvector, which keeps the unit suite and a local deployment functional while
    PostgreSQL uses :class:`PgVectorMemoryIndex`.
    """

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine
        self._ready = False
        self._lock = asyncio.Lock()

    async def _ensure(self) -> None:
        if self._ready:
            return
        async with self._lock:
            if self._ready:
                return
            try:
                async with self._engine.begin() as connection:
                    await connection.execute(text(_JSON_TABLE))
                    await connection.execute(text(_JSON_INDEX))
            except SQLAlchemyError as exc:
                raise MemoryIndexError("The memory index is unavailable.") from exc
            self._ready = True

    async def upsert(
        self,
        *,
        memory_id: str,
        shadow_id: str,
        kind: MemoryKind,
        vector: list[float],
    ) -> None:
        values = _normalized(vector)
        if values is None:
            raise MemoryIndexError("The embedding is empty or malformed.")
        await self._ensure()
        try:
            async with self._engine.begin() as connection:
                await connection.execute(
                    text(
                        "INSERT INTO memory_embeddings "
                        "(memory_id, shadow_id, kind, embedding, created_at) "
                        "VALUES (:memory_id, :shadow_id, :kind, :embedding, :created_at) "
                        "ON CONFLICT (memory_id) DO UPDATE SET "
                        "shadow_id = excluded.shadow_id, "
                        "kind = excluded.kind, "
                        "embedding = excluded.embedding"
                    ),
                    {
                        "memory_id": memory_id,
                        "shadow_id": shadow_id,
                        "kind": kind.value,
                        "embedding": json.dumps(values),
                        "created_at": utcnow().astimezone(UTC).isoformat(),
                    },
                )
        except SQLAlchemyError as exc:
            raise MemoryIndexError("The memory index is unavailable.") from exc

    async def remove(self, memory_id: str) -> None:
        await self._ensure()
        try:
            async with self._engine.begin() as connection:
                await connection.execute(
                    text("DELETE FROM memory_embeddings WHERE memory_id = :memory_id"),
                    {"memory_id": memory_id},
                )
        except SQLAlchemyError as exc:
            raise MemoryIndexError("The memory index is unavailable.") from exc

    async def search(
        self,
        *,
        shadow_id: str,
        vector: list[float],
        kinds: list[MemoryKind] | None,
        limit: int,
    ) -> list[IndexHit]:
        values = _normalized(vector)
        if values is None:
            raise MemoryIndexError("The embedding is empty or malformed.")
        await self._ensure()
        statement = (
            "SELECT memory_id, kind, embedding, created_at FROM memory_embeddings "
            "WHERE shadow_id = :shadow_id"
        )
        parameters: dict[str, object] = {"shadow_id": shadow_id}
        if kinds:
            placeholders = ", ".join(f":kind_{index}" for index in range(len(kinds)))
            statement += f" AND kind IN ({placeholders})"
            parameters.update({f"kind_{index}": kind.value for index, kind in enumerate(kinds)})
        try:
            async with self._engine.connect() as connection:
                rows = (await connection.execute(text(statement), parameters)).mappings().all()
        except SQLAlchemyError as exc:
            raise MemoryIndexError("The memory index is unavailable.") from exc

        ranked: list[tuple[float, str, str]] = []
        for row in rows:
            try:
                stored = json.loads(row["embedding"])
            except TypeError, ValueError:
                continue
            if not isinstance(stored, list):
                continue
            similarity = _cosine(values, [float(value) for value in stored])
            ranked.append((similarity, str(row["created_at"]), str(row["memory_id"])))
        ranked.sort(reverse=True)
        return [
            IndexHit(memory_id=identifier, similarity=score)
            for score, _, identifier in ranked[:limit]
        ]


class PgVectorMemoryIndex:
    """Vector index backed by pgvector and the cosine-distance operator."""

    def __init__(self, engine: AsyncEngine, *, dimensions: int) -> None:
        self._engine = engine
        self._dimensions = dimensions
        self._ready = False
        self._lock = asyncio.Lock()

    async def _ensure(self) -> None:
        if self._ready:
            return
        async with self._lock:
            if self._ready:
                return
            try:
                async with self._engine.begin() as connection:
                    await connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                    await connection.execute(
                        text(
                            "CREATE TABLE IF NOT EXISTS memory_embeddings ("
                            "memory_id VARCHAR(36) PRIMARY KEY, "
                            "shadow_id VARCHAR(36) NOT NULL, "
                            "kind VARCHAR(32) NOT NULL, "
                            f"embedding vector({self._dimensions}) NOT NULL, "
                            "created_at TIMESTAMPTZ NOT NULL)"
                        )
                    )
                    await connection.execute(
                        text(
                            "CREATE INDEX IF NOT EXISTS ix_memory_embeddings_shadow "
                            "ON memory_embeddings (shadow_id)"
                        )
                    )
            except SQLAlchemyError as exc:
                raise MemoryIndexError("The memory index is unavailable.") from exc
            self._ready = True

    @staticmethod
    def _literal(vector: list[float]) -> str:
        return "[" + ",".join(repr(float(value)) for value in vector) + "]"

    async def upsert(
        self,
        *,
        memory_id: str,
        shadow_id: str,
        kind: MemoryKind,
        vector: list[float],
    ) -> None:
        values = _normalized(vector)
        if values is None:
            raise MemoryIndexError("The embedding is empty or malformed.")
        if len(values) != self._dimensions:
            raise MemoryIndexError("The embedding does not match the index dimensions.")
        await self._ensure()
        try:
            async with self._engine.begin() as connection:
                await connection.execute(
                    text(
                        "INSERT INTO memory_embeddings "
                        "(memory_id, shadow_id, kind, embedding, created_at) "
                        "VALUES (:memory_id, :shadow_id, :kind, CAST(:embedding AS vector), "
                        ":created_at) "
                        "ON CONFLICT (memory_id) DO UPDATE SET "
                        "shadow_id = excluded.shadow_id, "
                        "kind = excluded.kind, "
                        "embedding = excluded.embedding"
                    ),
                    {
                        "memory_id": memory_id,
                        "shadow_id": shadow_id,
                        "kind": kind.value,
                        "embedding": self._literal(values),
                        "created_at": utcnow(),
                    },
                )
        except SQLAlchemyError as exc:
            raise MemoryIndexError("The memory index is unavailable.") from exc

    async def remove(self, memory_id: str) -> None:
        await self._ensure()
        try:
            async with self._engine.begin() as connection:
                await connection.execute(
                    text("DELETE FROM memory_embeddings WHERE memory_id = :memory_id"),
                    {"memory_id": memory_id},
                )
        except SQLAlchemyError as exc:
            raise MemoryIndexError("The memory index is unavailable.") from exc

    async def search(
        self,
        *,
        shadow_id: str,
        vector: list[float],
        kinds: list[MemoryKind] | None,
        limit: int,
    ) -> list[IndexHit]:
        values = _normalized(vector)
        if values is None:
            raise MemoryIndexError("The embedding is empty or malformed.")
        if len(values) != self._dimensions:
            raise MemoryIndexError("The embedding does not match the index dimensions.")
        await self._ensure()
        statement = (
            "SELECT memory_id, 1 - (embedding <=> CAST(:embedding AS vector)) AS similarity "
            "FROM memory_embeddings WHERE shadow_id = :shadow_id"
        )
        parameters: dict[str, object] = {
            "shadow_id": shadow_id,
            "embedding": self._literal(values),
            "limit": limit,
        }
        if kinds:
            placeholders = ", ".join(f":kind_{index}" for index in range(len(kinds)))
            statement += f" AND kind IN ({placeholders})"
            parameters.update({f"kind_{index}": kind.value for index, kind in enumerate(kinds)})
        statement += " ORDER BY embedding <=> CAST(:embedding AS vector) LIMIT :limit"
        try:
            async with self._engine.connect() as connection:
                rows = (await connection.execute(text(statement), parameters)).mappings().all()
        except SQLAlchemyError as exc:
            raise MemoryIndexError("The memory index is unavailable.") from exc
        return [
            IndexHit(
                memory_id=str(row["memory_id"]),
                similarity=max(0.0, min(1.0, float(row["similarity"]))),
            )
            for row in rows
        ]


def build_memory_index(engine: AsyncEngine, *, dimensions: int) -> MemoryIndex:
    """Return the index adapter the engine's dialect can serve."""
    if engine.dialect.name == "postgresql":
        return PgVectorMemoryIndex(engine, dimensions=dimensions)
    return SqliteMemoryIndex(engine)
