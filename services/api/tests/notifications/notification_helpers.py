"""Seed helpers for the notification tests.

The test directory is not a package, so helpers live in a plain module next to the
fixtures rather than in ``conftest`` itself.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.persistence.database import Database
from app.persistence.models.enums import (
    DigestItemCategory,
    DigestState,
    DigestTargetType,
    NotificationChannel,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.persistence.models.identity import User
from app.persistence.models.notifications import Digest, DigestItem, NotificationPreference

NOW = datetime(2026, 12, 9, 9, 0, tzinfo=UTC)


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


async def create_digest(
    database: Database,
    *,
    user_id: str,
    period_end: datetime,
    state: DigestState = DigestState.DELIVERED,
    delivered_at: datetime | None = None,
    period_start: datetime | None = None,
    generated_at: datetime | None = None,
) -> Digest:
    """Persist one digest for the owner's period ending at ``period_end``."""
    digest = Digest(
        id=str(uuid4()),
        user_id=user_id,
        period_start=period_start or period_end - timedelta(days=1),
        period_end=period_end,
        generated_at=generated_at or period_end,
        state=state,
        delivered_at=delivered_at
        if delivered_at is not None
        else (period_end if state is DigestState.DELIVERED else None),
    )
    async with database.session() as session:
        session.add(digest)
        await session.commit()
    return digest


async def create_digest_item(
    database: Database,
    *,
    digest_id: str,
    category: DigestItemCategory,
    target_id: str,
    occurred_at: datetime,
    target_type: DigestTargetType = DigestTargetType.THREAD,
) -> DigestItem:
    item = DigestItem(
        id=str(uuid4()),
        digest_id=digest_id,
        category=category,
        target_type=target_type,
        target_id=target_id,
        occurred_at=occurred_at,
    )
    async with database.session() as session:
        session.add(item)
        await session.commit()
    return item