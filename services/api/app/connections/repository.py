"""Async SQLAlchemy access to the mirrored ``connections`` table (C-001; FEAT-006).

The connector service owns every grant and its token material (C-006). This
module only touches a local mirror row a provider lifecycle event names, so a
retained row can be marked unusable for the action log. It never lists or
inserts a grant.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.connections.models import Connection
from app.persistence.models.enums import ConnectionStatus


async def get_connection_by_id(
    session: AsyncSession, connection_id: str
) -> Connection | None:
    """Return one mirrored grant by identifier without an owner filter.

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


__all__ = [
    "get_connection_by_id",
    "mark_provider_unusable",
]
