"""Async SQLAlchemy engine and session factory.

The gateway creates one engine per process during startup and disposes it on
shutdown. The health probe is the only query this baseline issues; domain modules
add their own repositories behind this session factory.
"""

from __future__ import annotations

import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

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
