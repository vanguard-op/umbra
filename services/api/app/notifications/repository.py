"""Notification preference queries (C-001; Screen 18).

Only this module's table is read or written here, and every query is scoped by the
owner identifier so a caller cannot reach another owner's preference.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.notifications.models import NotificationPreference
from app.persistence.models.enums import NotificationChannel


async def get_preference(
    session: AsyncSession, *, user_id: str
) -> NotificationPreference | None:
    """Return the owner's saved preference, or ``None`` when it was never saved."""
    return await session.scalar(
        select(NotificationPreference).where(NotificationPreference.user_id == user_id)
    )


async def add_preference(
    session: AsyncSession,
    *,
    user_id: str,
    digest_hour: int,
    channels: NotificationChannel,
    quiet_start: str | None,
    quiet_end: str | None,
) -> NotificationPreference:
    """Persist a first preference for the owner."""
    preference = NotificationPreference(
        user_id=user_id,
        digest_hour=digest_hour,
        channels=channels,
        quiet_start=quiet_start,
        quiet_end=quiet_end,
    )
    session.add(preference)
    await session.flush()
    return preference


__all__ = ["add_preference", "get_preference"]
