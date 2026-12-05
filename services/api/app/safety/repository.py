"""Async SQLAlchemy access to the ``reports`` table (C-001; FEAT-010).

This is the only module that reads or writes report rows. Listing is always
scoped by the reporter in SQL, so one person's cases are never fetched by
identifier and ownership-checked in Python.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models.enums import ReportStatus
from app.safety.models import Report
from app.safety.pagination import decode_cursor


class SqlReportRepository:
    """``Report`` reads and writes bound to one request session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, report: Report) -> None:
        self._session.add(report)
        await self._session.flush()

    async def list_for_reporter(
        self,
        reporter_user_id: str,
        *,
        status: ReportStatus | None,
        cursor: str | None,
        limit: int,
    ) -> Sequence[Report]:
        statement = select(Report).where(Report.reporter_user_id == reporter_user_id)
        if status is not None:
            statement = statement.where(Report.status == status)
        if cursor is not None:
            position = decode_cursor(cursor)
            statement = statement.where(
                or_(
                    Report.created_at < position.created_at,
                    and_(
                        Report.created_at == position.created_at,
                        Report.id < position.report_id,
                    ),
                )
            )
        statement = statement.order_by(Report.created_at.desc(), Report.id.desc()).limit(limit + 1)
        return list((await self._session.scalars(statement)).all())


__all__ = ["SqlReportRepository"]
