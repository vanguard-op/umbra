"""Seed helpers for the notification tests.

The test directory is not a package, so helpers live in a plain module next to the
fixtures rather than in ``conftest`` itself.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from app.persistence.database import Database
from app.persistence.models.enums import (
    NotificationChannel,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.persistence.models.identity import User
from app.persistence.models.notifications import NotificationPreference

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
        age_attested_at=NOW,
        status=status,
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(user)
        await session.commit()
    return user


async def create_preference(
    database: Database,
    *,
    user_id: str,
    digest_hour: int = 9,
    channels: NotificationChannel = NotificationChannel.PUSH,
    quiet_start: str | None = None,
    quiet_end: str | None = None,
) -> NotificationPreference:
    preference = NotificationPreference(
        id=str(uuid4()),
        user_id=user_id,
        digest_hour=digest_hour,
        channels=channels,
        quiet_start=quiet_start,
        quiet_end=quiet_end,
    )
    async with database.session() as session:
        session.add(preference)
        await session.commit()
    return preference
