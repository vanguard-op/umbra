"""Record when a thread entered closed.

Revision ID: 0024_thread_closed_at
Revises: 0023_friendship_voice
Create Date: 2026-12-09

A resolved thread has no resolution time before this revision, so the digest
files it by its last message instead of the moment it closed. Every close
transition writes Thread.closedAt once and no later change moves it; a row
closed before this revision keeps null and reads as its last message
(C-001 revision 19, FEAT-004, FEAT-012).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0024_thread_closed_at"
down_revision: str | Sequence[str] | None = "0023_friendship_voice"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "threads",
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    with op.batch_alter_table("threads", schema=None) as batch_op:
        batch_op.drop_column("closed_at")
