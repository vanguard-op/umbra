"""Notification preference and digest queries (C-001; Screens 18 and 27).

Only this module's tables are read or written here, and every query is scoped by
the owner identifier so a caller cannot reach another owner's preference or
digest history.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.notifications.models import Digest, DigestItem, NotificationPreference
from app.notifications.pagination import decode_cursor
from app.persistence.models.enums import NotificationChannel


async def get_preference(
    session: AsyncSession, *, user_id: str
) -> NotificationPreference | None:
    """Return the owner's saved preference, or None when it was never saved."""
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


async def list_digests(
    session: AsyncSession,
    *,
    owner_user_id: str,
    cursor: str | None,
    limit: int,
) -> list[Digest]:
    """Return one owner-scoped digest page, newest period first."""
    statement = select(Digest).where(Digest.user_id == owner_user_id)
    if cursor is not None:
        period_end, identifier = decode_cursor(cursor)
        statement = statement.where(
            or_(
                Digest.period_end < period_end,
                and_(
                    Digest.period_end == period_end,
                    Digest.id < identifier,
                ),
            )
        )
    statement = statement.order_by(Digest.period_end.desc(), Digest.id.desc()).limit(
        limit + 1
    )
    return list((await session.scalars(statement)).all())


async def get_digest(
    session: AsyncSession, *, owner_user_id: str, digest_id: str
) -> Digest | None:
    """Return one digest the caller owns, or None for any other digest."""
    return await session.scalar(
        select(Digest).where(Digest.id == digest_id, Digest.user_id == owner_user_id)
    )


async def latest_digest(
    session: AsyncSession, *, owner_user_id: str
) -> Digest | None:
    """Return the owner's newest digest by period end, or None."""
    return await session.scalar(
        select(Digest)
        .where(Digest.user_id == owner_user_id)
        .order_by(Digest.period_end.desc(), Digest.id.desc())
        .limit(1)
    )


async def list_items(
    session: AsyncSession, *, digest_ids: Sequence[str]
) -> list[DigestItem]:
    """Return every item of the named digests in one query."""
    if not digest_ids:
        return []
    return list(
        (
            await session.scalars(
                select(DigestItem).where(DigestItem.digest_id.in_(list(digest_ids)))
            )
        ).all()
    )


__all__ = [
    "add_preference",
    "get_digest",
    "get_preference",
    "latest_digest",
    "list_digests",
    "list_items",
]