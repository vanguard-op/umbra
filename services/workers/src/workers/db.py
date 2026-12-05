"""Async SQLAlchemy engine and the transactional scope a handler uses.

Workers run no DDL; a job that needs a column or an index reports it to the data
area that owns the Alembic migrations. A handler opens one ``session_scope`` per
unit of work; the scope commits on success and rolls back on any error, so an
effect is never half-recorded.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


class Database:
    """Owns the process-wide async engine and session factory."""

    def __init__(self, url: str) -> None:
        self._engine: AsyncEngine = create_async_engine(url, pool_pre_ping=True)
        self._session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
            self._engine,
            expire_on_commit=False,
        )

    @property
    def engine(self) -> AsyncEngine:
        return self._engine

    @asynccontextmanager
    async def session_scope(self) -> AsyncIterator[AsyncSession]:
        """Yield one session; commit when the block exits cleanly."""
        async with self._session_factory() as session:
            try:
                yield session
                await session.commit()
            except BaseException:
                await session.rollback()
                raise

    async def dispose(self) -> None:
        """Release pooled connections at shutdown."""
        await self._engine.dispose()


__all__ = ["Database"]
