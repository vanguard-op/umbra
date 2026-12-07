"""Async SQLAlchemy engine, session factory, and unit of work.

The gateway creates one engine per process during startup and disposes it on
shutdown. A request's service layer opens one unit of work, commits once, and
rolls back on failure; a router never commits (services/api/AGENTS.md).

The pool is sized from the process settings (NFR-001). A request's unit of work
stays open while it calls another module's service, and that service opens its
own session, so one in-flight turn holds several pool connections. The engine
default of 5 + 10 overflow cannot serve the declared thread concurrency; the
settings carry the size instead. A non-PostgreSQL URL keeps its own pool
configuration, because the SQLAlchemy queue-pool arguments do not apply there.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import make_url, text
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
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

    def __init__(
        self,
        url: str,
        *,
        pool_size: int | None = None,
        max_overflow: int | None = None,
        pool_timeout_seconds: float | None = None,
        pool_recycle_seconds: int | None = None,
    ) -> None:
        options: dict[str, object] = {"pool_pre_ping": True}
        # Queue-pool sizing only exists for the PostgreSQL driver this service
        # ships; SQLite (the unit-test double) owns its pool and rejects them.
        if _uses_queue_pool(url):
            if pool_size is not None:
                options["pool_size"] = pool_size
            if max_overflow is not None:
                options["max_overflow"] = max_overflow
            if pool_timeout_seconds is not None:
                options["pool_timeout"] = pool_timeout_seconds
            if pool_recycle_seconds is not None:
                options["pool_recycle"] = pool_recycle_seconds
        self._engine: AsyncEngine = create_async_engine(url, **options)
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


def _uses_queue_pool(url: str) -> bool:
    """Return whether the URL's driver takes the queue-pool sizing arguments."""
    try:
        return make_url(url).get_backend_name() == "postgresql"
    except ArgumentError:  # pragma: no cover - the settings validator rejects this
        return False
