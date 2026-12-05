"""Report table (FEAT-010, FEAT-011, C-001).

A report is the recipient's abuse or safety case. The thread and message are
optional because a report can describe a conversation without naming one message.
A report outlives its reporter: deleting the account clears ``reporter_user_id``
while ``reporter_ref`` stays as the pseudonymous case reference (FEAT-010,
NFR-036). A safety-check case keeps no reporter at all and links the hold it
reviews.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import ReportCategory, ReportSource, ReportStatus


class Report(Base):
    """One abuse or safety report about a thread or message."""

    __tablename__ = "reports"
    __table_args__ = (
        Index("ix_reports_status_created_at", "status", "created_at"),
        Index("ix_reports_reporter_user_id", "reporter_user_id"),
        Index("ix_reports_reporter_ref", "reporter_ref"),
        Index("ix_reports_thread_id", "thread_id"),
        Index("ix_reports_message_id", "message_id"),
        Index("ix_reports_hold_id", "hold_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    # FEAT-010: the account link is cleared on deletion; reporter_ref survives.
    reporter_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reporter_ref: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source: Mapped[ReportSource] = mapped_column(
        enum_type(ReportSource, "report_source"), nullable=False
    )
    hold_id: Mapped[str | None] = mapped_column(
        ForeignKey("message_holds.id", ondelete="SET NULL"), nullable=True
    )
    thread_id: Mapped[str | None] = mapped_column(
        ForeignKey("threads.id", ondelete="SET NULL"), nullable=True
    )
    message_id: Mapped[str | None] = mapped_column(
        ForeignKey("messages.id", ondelete="SET NULL"), nullable=True
    )
    category: Mapped[ReportCategory] = mapped_column(
        enum_type(ReportCategory, "report_category"), nullable=False
    )
    detail: Mapped[str] = mapped_column(String(2000), nullable=False)
    status: Mapped[ReportStatus] = mapped_column(
        enum_type(ReportStatus, "report_status"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
