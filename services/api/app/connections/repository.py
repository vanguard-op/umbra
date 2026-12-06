"""Async SQLAlchemy access to the ``connections`` table (C-001; FEAT-006).

This is the only module that reads or writes the table. Every query filters by
the caller's identifier in SQL, so a row is never fetched and ownership-checked
in Python.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.connections.models import Connection
from app.connections.pagination import decode_cursor
from app.persistence.models.enums import ConnectionStatus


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


def mark_revoked(connection: Connection, *, revoked_at: datetime) -> None:
    """Record owner revocation and clear the vault reference (NFR-035).

    The connectors service deletes the secret behind ``token_ref``; this row is
    the source of truth that stops every dependent action, because the executor
    refuses a connection whose status is not ``active``.
    """
    connection.status = ConnectionStatus.REVOKED
    connection.revoked_at = revoked_at
    connection.token_ref = None


__all__ = ["get_connection", "list_connections", "mark_revoked"]
