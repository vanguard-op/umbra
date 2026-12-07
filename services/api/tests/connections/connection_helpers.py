"""Seed helpers for the connection tests.

The test directory is not a package, so helpers live in a plain module next to
the fixtures rather than in ``conftest`` itself. Grant fixtures build the
connector's C-006 view; no local connection row is seeded because the connector
is the authority for grants.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.gateway.connector_contract import GrantViewModel
from app.persistence.database import Database
from app.persistence.models.enums import (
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


def grant(
    *,
    user_id: str,
    provider: str = "google",
    scopes: str = "gmail.modify calendar",
    status: str = "active",
    connection_id: str | None = None,
    connected_at: datetime | None = None,
    revoked_at: datetime | None = None,
) -> GrantViewModel:
    """Build one C-006 grant view without token material."""
    return GrantViewModel(
        id=connection_id or str(uuid4()),
        userId=user_id,
        provider=provider,  # type: ignore[arg-type]
        scopes=scopes,
        status=status,  # type: ignore[arg-type]
        connectedAt=connected_at or NOW,
        revokedAt=revoked_at,
    )


def minutes_ago(minutes: int) -> datetime:
    return NOW - timedelta(minutes=minutes)


__all__ = ["NOW", "create_user", "grant", "minutes_ago"]
