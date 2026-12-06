"""Async SQLAlchemy engine and session lifecycle for the connector store.

The connector owns connection metadata only. Token material lives in the vault
and never enters this database (services/connectors/AGENTS.md, NFR-035).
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

logger = logging.getLogger("app.db")


class Database:
    """Owns the process-wide async engine and session factory."""

    def __init__(self, url: str) -> None:
        self._engine: AsyncEngine = create_async_engine(url, pool_pre_ping=True)
        self._sessions: async_sessionmaker[AsyncSession] = async_sessionmaker(
            self._engine,
            expire_on_commit=False,
        )

    @property
    def engine(self) -> AsyncEngine:
        return self._engine

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """Yield a session; the caller commits its own unit of work."""
        async with self._sessions() as session:
            yield session

    async def ping(self) -> bool:
        """Return whether the relational store answers a trivial query."""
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
