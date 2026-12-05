"""Async SQLAlchemy engine, session factory, and unit of work.

The gateway creates one engine per process during startup and disposes it on
shutdown. A request's service layer opens one unit of work, commits once, and
rolls back on failure; a router never commits (services/api/AGENTS.md).
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.persistence.unit_of_work import UnitOfWork

logger = logging.getLogger("app.persistence")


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

    @property
    def sessions(self) -> async_sessionmaker[AsyncSession]:
        return self._session_factory

    def unit_of_work(self) -> UnitOfWork:
        """Open one transactional unit of work for a request."""
        return UnitOfWork(self._session_factory)

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """Yield a session for read-only work that does not need a transaction."""
        async with self._session_factory() as session:
            yield session

    async def ping(self) -> bool:
        """Return whether the primary relational store answers a trivial query."""
        try:
            async with self._engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            return True
        except (SQLAlchemyError, OSError, TimeoutError) as exc:
            # Log the failure class only; the exception text can carry the URL.
            logger.warning(
                "database health probe failed",
                extra={"errorType": type(exc).__name__},
            )
            return False

    async def dispose(self) -> None:
        await self._engine.dispose()
