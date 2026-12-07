"""Async SQLAlchemy access to the ``connections`` table (C-001; FEAT-006).

This is the only module that reads or writes the table. Every query filters by
the caller's identifier in SQL, so a row is never fetched and ownership-checked
in Python.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.connections.models import Connection
from app.connections.pagination import decode_cursor
from app.persistence.models.enums import ConnectionProvider, ConnectionStatus


def _apply_cursor(
    statement: object,
    *,
    timestamp_column: object,
    identifier_column: object,
    cursor: str | None,
) -> object:
    if cursor is None:
        return statement
    timestamp, identifier = decode_cursor(cursor)
    return statement.where(
        or_(
            timestamp_column < timestamp,
            and_(timestamp_column == timestamp, identifier_column < identifier),
        )
    )


async def list_connections(
    session: AsyncSession,
    *,
    owner_user_id: str,
    cursor: str | None,
    limit: int,
) -> list[Connection]:
    """Return one owner-scoped connection page, newest first."""
    statement = select(Connection).where(Connection.user_id == owner_user_id)
    statement = _apply_cursor(
        statement,
        timestamp_column=Connection.connected_at,
        identifier_column=Connection.id,
        cursor=cursor,
    )
    statement = statement.order_by(
        Connection.connected_at.desc(), Connection.id.desc()
    ).limit(limit + 1)
    return list((await session.scalars(statement)).all())


async def get_connection(
    session: AsyncSession, *, owner_user_id: str, connection_id: str
) -> Connection | None:
    """Return one connection the caller owns."""
    return await session.scalar(
        select(Connection).where(
            Connection.id == connection_id,
            Connection.user_id == owner_user_id,
        )
    )


async def get_latest_connection_for_providers(
    session: AsyncSession,
    *,
    owner_user_id: str,
    providers: Sequence[ConnectionProvider],
) -> Connection | None:
    """Return the newest grant that can serve one action's target service.

    A target service can be served by more than one provider (Google or Microsoft
    for email and calendar), so the owner's most recently connected grant wins.
    The row is returned whatever its state, so the executor can stop before a
    provider call and distinguish a revoked grant (cancel the action) from an
    invalidated one (pause and ask for a reconnect). The connector re-checks the
    granted capability and scope before any call, so a stale choice still fails
    closed (C-006, FEAT-006).
    """
    return await session.scalar(
        select(Connection)
        .where(
            Connection.user_id == owner_user_id,
            Connection.provider.in_(list(providers)),
        )
        .order_by(Connection.connected_at.desc(), Connection.id.desc())
        .limit(1)
    )


async def get_connection_by_id(
    session: AsyncSession, connection_id: str
) -> Connection | None:
    """Return one grant by identifier without an owner filter.

    The provider-webhook relay has no owner session; it maps a provider event to
    the local mirror of the grant the connector names (C-006).
    """
    return await session.scalar(
        select(Connection).where(Connection.id == connection_id)
    )


def mark_provider_unusable(connection: Connection) -> None:
    """Mirror a provider-reported revocation or invalidation as ``error``.

    Only the connector owns token material, so this clears the local vault
    reference without claiming a final owner revocation: ``revokedAt`` stays
    unset and Connections offers a reconnect (C-006, NFR-035).
    """
    connection.status = ConnectionStatus.ERROR
    connection.token_ref = None


def mark_revoked(connection: Connection, *, revoked_at: datetime) -> None:
    """Record owner revocation and clear the vault reference (NFR-035).

    The connectors service deletes the secret behind ``token_ref``; this row is
    the source of truth that stops every dependent action, because the executor
    refuses a connection whose status is not ``active``.
    """
    connection.status = ConnectionStatus.REVOKED
    connection.revoked_at = revoked_at
    connection.token_ref = None


__all__ = [
    "get_connection",
    "get_connection_by_id",
    "get_latest_connection_for_providers",
    "list_connections",
    "mark_provider_unusable",
    "mark_revoked",
]
