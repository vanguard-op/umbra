"""Async SQLAlchemy access to the ``shadow_memories`` table (C-001; FEAT-002).

This is the only module that reads or writes memory rows. Every query is scoped
by the shadow the caller resolved through the shadow service, so a memory is
never fetched by identifier and ownership-checked in Python. Retrieval always
filters on ``status = active`` in SQL: a deleted or corrected memory cannot be
cited even if its vector is still present in the index.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.memory.models import ShadowMemory
from app.memory.pagination import decode_cursor
from app.persistence.models.enums import MemoryKind, MemoryStatus


def _apply_cursor(
    statement: object,
    *,
    cursor: str | None,
) -> object:
    if cursor is None:
        return statement
    timestamp, identifier = decode_cursor(cursor)
    return statement.where(
        or_(
            ShadowMemory.created_at < timestamp,
            and_(
                ShadowMemory.created_at == timestamp,
                ShadowMemory.id < identifier,
            ),
        )
    )


class SqlMemoryRepository:
    """``ShadowMemory`` reads and writes bound to one request session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, memory: ShadowMemory) -> None:
        self._session.add(memory)
        await self._session.flush()

    async def get_for_shadow(self, shadow_id: str, memory_id: str) -> ShadowMemory | None:
        return await self._session.scalar(
            select(ShadowMemory).where(
                ShadowMemory.shadow_id == shadow_id,
                ShadowMemory.id == memory_id,
            )
        )

    async def list_for_shadow(
        self,
        shadow_id: str,
        *,
        status: MemoryStatus | None,
        kind: MemoryKind | None,
        cursor: str | None,
        limit: int,
    ) -> list[ShadowMemory]:
        statement = select(ShadowMemory).where(ShadowMemory.shadow_id == shadow_id)
        if status is None:
            # The owner's review list shows what the shadow may still know or is
            # asking about; a deleted memory is gone from every read path.
            statement = statement.where(ShadowMemory.status != MemoryStatus.DELETED)
        else:
            statement = statement.where(ShadowMemory.status == status)
        if kind is not None:
            statement = statement.where(ShadowMemory.kind == kind)
        statement = _apply_cursor(statement, cursor=cursor)
        statement = statement.order_by(
            ShadowMemory.created_at.desc(), ShadowMemory.id.desc()
        ).limit(limit + 1)
        return list((await self._session.scalars(statement)).all())

    async def list_active(
        self,
        shadow_id: str,
        *,
        kinds: Sequence[MemoryKind] | None,
        limit: int,
        exclude_ids: Sequence[str] = (),
    ) -> list[ShadowMemory]:
        statement = select(ShadowMemory).where(
            ShadowMemory.shadow_id == shadow_id,
            ShadowMemory.status == MemoryStatus.ACTIVE,
        )
        if kinds:
            statement = statement.where(ShadowMemory.kind.in_(list(kinds)))
        if exclude_ids:
            statement = statement.where(ShadowMemory.id.not_in(list(exclude_ids)))
        statement = statement.order_by(
            ShadowMemory.updated_at.desc(), ShadowMemory.id.desc()
        ).limit(limit)
        return list((await self._session.scalars(statement)).all())

    async def get_active_by_ids(
        self,
        shadow_id: str,
        memory_ids: Sequence[str],
        *,
        kinds: Sequence[MemoryKind] | None,
    ) -> dict[str, ShadowMemory]:
        if not memory_ids:
            return {}
        statement = select(ShadowMemory).where(
            ShadowMemory.shadow_id == shadow_id,
            ShadowMemory.id.in_(list(memory_ids)),
            ShadowMemory.status == MemoryStatus.ACTIVE,
        )
        if kinds:
            statement = statement.where(ShadowMemory.kind.in_(list(kinds)))
        rows = (await self._session.scalars(statement)).all()
        return {row.id: row for row in rows}

    async def list_active_same_kind(
        self,
        shadow_id: str,
        *,
        kind: MemoryKind,
        exclude_id: str,
    ) -> list[ShadowMemory]:
        statement = select(ShadowMemory).where(
            ShadowMemory.shadow_id == shadow_id,
            ShadowMemory.kind == kind,
            ShadowMemory.status == MemoryStatus.ACTIVE,
            ShadowMemory.id != exclude_id,
        )
        return list((await self._session.scalars(statement)).all())

    async def exists_non_deleted(self, shadow_id: str, content: str) -> bool:
        statement = (
            select(ShadowMemory.id)
            .where(
                ShadowMemory.shadow_id == shadow_id,
                ShadowMemory.content == content,
                ShadowMemory.status != MemoryStatus.DELETED,
            )
            .limit(1)
        )
        return await self._session.scalar(statement) is not None
