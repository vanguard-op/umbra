"""Seed helpers for the connection tests.

The test directory is not a package, so helpers live in a plain module next to
the fixtures rather than in ``conftest`` itself.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.persistence.database import Database
from app.persistence.models.connections import Connection
from app.persistence.models.enums import (
    ConnectionProvider,
    ConnectionStatus,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.persistence.models.identity import User

NOW = datetime.now(UTC)


async def create_user(
    database: Database,
    *,
    display_name: str = "Dana Whitfield",
    role: UserRole = UserRole.USER,
    status: UserStatus = UserStatus.ACTIVE,
) -> User:
    user_id = str(uuid4())
    user = User(
        id=user_id,
        display_name=display_name,
        email=f"{user_id}@example.test",
        locale=UserLocale.EN_US,
        role=role,
        age_attested_at=NOW if status is UserStatus.ACTIVE else None,
        status=status,
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(user)
        await session.commit()
    return user


async def create_connection(
    database: Database,
    *,
    user_id: str,
    provider: ConnectionProvider = ConnectionProvider.GOOGLE,
    scopes: str = "https://www.googleapis.com/auth/gmail.modify",
    status: ConnectionStatus = ConnectionStatus.ACTIVE,
    token_ref: str | None = "vault/connection-secret-reference",
    connected_at: datetime | None = None,
    revoked_at: datetime | None = None,
) -> Connection:
    connection = Connection(
        id=str(uuid4()),
        user_id=user_id,
        provider=provider,
        scopes=scopes,
        status=status,
        token_ref=token_ref,
        connected_at=connected_at or NOW,
        revoked_at=revoked_at,
    )
    async with database.session() as session:
        session.add(connection)
        await session.commit()
    return connection


async def read_connection(database: Database, connection_id: str) -> Connection | None:
    async with database.session() as session:
        return await session.get(Connection, connection_id)


def minutes_ago(minutes: int) -> datetime:
    return NOW - timedelta(minutes=minutes)
