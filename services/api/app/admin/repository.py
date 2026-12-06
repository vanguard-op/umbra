"""Read composition and the case-resolution write for the admin surface (C-002).

The admin console consumes the report store plus the conversation, action,
friendship, shadow, and account projections one case needs (architecture: Admin
Console). This repository owns the read query set and the one conditional report
state write the frozen admin contract declares; every privileged mutation still
writes its audit entry through ``app.audit.service`` inside the caller's unit of
work, and no other module inserts an audit row.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models.actions import Action
from app.persistence.models.conversations import (
    Message,
    MessageHold,
    Thread,
    ThreadParticipant,
)
from app.persistence.models.enums import (
    ActionStatus,
    MessageHoldStatus,
    ReportCategory,
    ReportStatus,
)
from app.persistence.models.identity import Shadow, User
from app.persistence.models.safety import Report
from app.persistence.models.social import Friendship
from app.safety.pagination import decode_cursor


class AdminUserRepository:
    """Account and shadow reads the staff sign-in path needs."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        result = await self._session.scalars(
            select(User).where(User.email == normalized).limit(1)
        )
        return result.one_or_none()

    async def by_id(self, user_id: str) -> User | None:
        return await self._session.get(User, user_id)

    async def shadow_for(self, user_id: str) -> Shadow | None:
        result = await self._session.scalars(
            select(Shadow).where(Shadow.user_id == user_id).limit(1)
        )
        return result.one_or_none()


class AdminCaseRepository:
    """The read set and the state write one admin case needs."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_report(self, report_id: str) -> Report | None:
        return await self._session.get(Report, report_id)

    async def list_reports(
        self,
        *,
        status: ReportStatus | None,
        category: ReportCategory | None,
        cursor: str | None,
        limit: int,
    ) -> Sequence[Report]:
        """Return one oldest-first page of cases, fetching one row past it.

        The queue orders open cases by age and keeps every other state in the
        same order, so a cursor stays stable across the whole queue. The cursor
        is a keyset position rather than an offset.
        """
        statement = select(Report)
        if status is not None:
            statement = statement.where(Report.status == status)
        if category is not None:
            statement = statement.where(Report.category == category)
        if cursor is not None:
            position = decode_cursor(cursor)
            statement = statement.where(
                or_(
                    Report.created_at > position.created_at,
                    and_(
                        Report.created_at == position.created_at,
                        Report.id > position.report_id,
                    ),
                )
            )
        statement = statement.order_by(
            Report.created_at.asc(), Report.id.asc()
        ).limit(limit + 1)
        return list((await self._session.scalars(statement)).all())

    async def count_open_reports(self) -> int:
        """Count reports in the open state (Screen 20 metrics card)."""
        return await self._count(
            select(func.count()).select_from(Report).where(
                Report.status == ReportStatus.OPEN
            )
        )

    async def count_held_holds(self) -> int:
        """Count safety holds still awaiting a reviewer (Screen 20)."""
        return await self._count(
            select(func.count()).select_from(MessageHold).where(
                MessageHold.status == MessageHoldStatus.HELD
            )
        )

    async def count_failed_actions(self) -> int:
        """Count actions in the failed or cancelled state (Screen 20)."""
        return await self._count(
            select(func.count()).select_from(Action).where(
                Action.status.in_((ActionStatus.FAILED, ActionStatus.CANCELLED))
            )
        )

    async def _count(self, statement: object) -> int:
        value = await self._session.scalar(statement)
        return int(value or 0)

    async def get_shadow_by_id(self, shadow_id: str) -> Shadow | None:
        return await self._session.get(Shadow, shadow_id)

    async def get_thread(self, thread_id: str) -> Thread | None:
        return await self._session.get(Thread, thread_id)

    async def list_participants(self, thread_id: str) -> Sequence[ThreadParticipant]:
        result = await self._session.scalars(
            select(ThreadParticipant)
            .where(ThreadParticipant.thread_id == thread_id)
            .order_by(ThreadParticipant.joined_at.asc(), ThreadParticipant.id.asc())
        )
        return result.all()

    async def list_messages(self, thread_id: str) -> Sequence[Message]:
        result = await self._session.scalars(
            select(Message)
            .where(Message.thread_id == thread_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
        return result.all()

    async def list_actions(self, thread_id: str) -> Sequence[Action]:
        result = await self._session.scalars(
            select(Action)
            .where(Action.thread_id == thread_id)
            .order_by(Action.created_at.asc(), Action.id.asc())
        )
        return result.all()

    async def get_hold(self, hold_id: str) -> MessageHold | None:
        return await self._session.get(MessageHold, hold_id)

    async def decide_hold(
        self,
        hold_id: str,
        *,
        status: MessageHoldStatus,
        reviewed_by_user_id: str,
        reviewed_at: datetime,
    ) -> bool:
        """Record a reviewer decision on a still-held hold.

        The conditional update is the concurrency guard: two analysts acting on
        one hold cannot both record a decision, and the loser sees the first
        decision rather than silently overwriting it (FEAT-014).
        """
        result = await self._session.execute(
            update(MessageHold)
            .where(
                MessageHold.id == hold_id,
                MessageHold.status == MessageHoldStatus.HELD,
            )
            .values(
                status=status,
                reviewed_by_user_id=reviewed_by_user_id,
                reviewed_at=reviewed_at,
            )
        )
        return bool(result.rowcount)

    async def get_user(self, user_id: str) -> User | None:
        return await self._session.get(User, user_id)

    async def get_shadow(self, user_id: str) -> Shadow | None:
        result = await self._session.scalars(
            select(Shadow).where(Shadow.user_id == user_id).limit(1)
        )
        return result.one_or_none()

    async def find_friendship(
        self, first_user_id: str, second_user_id: str
    ) -> Friendship | None:
        """Return the newest friendship the pair shares, in either direction."""
        pair = or_(
            and_(
                Friendship.requester_id == first_user_id,
                Friendship.addressee_id == second_user_id,
            ),
            and_(
                Friendship.requester_id == second_user_id,
                Friendship.addressee_id == first_user_id,
            ),
        )
        result = await self._session.scalars(
            select(Friendship)
            .where(pair)
            .order_by(Friendship.created_at.desc(), Friendship.id.desc())
            .limit(1)
        )
        return result.one_or_none()

    async def mark_resolved(
        self,
        report_id: str,
        *,
        status: ReportStatus,
        resolved_at: datetime,
    ) -> bool:
        """Close an open or triaged case; a decided case changes nothing.

        The conditional update is the concurrency guard: two analysts acting on
        one case cannot both record a decision, and the loser sees the first
        decision rather than silently overwriting it (FEAT-014).
        """
        result = await self._session.execute(
            update(Report)
            .where(
                Report.id == report_id,
                Report.status.in_((ReportStatus.OPEN, ReportStatus.TRIAGED)),
            )
            .values(status=status, resolved_at=resolved_at)
        )
        return bool(result.rowcount)


__all__ = ["AdminCaseRepository", "AdminUserRepository"]
