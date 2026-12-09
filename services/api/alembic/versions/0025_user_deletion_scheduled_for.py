"""Record when an account's deletion window closes.

Revision ID: 0025_user_deletion_scheduled_for
Revises: 0024_thread_closed_at
Create Date: 2026-12-09

FEAT-001 and NFR-031 refuse an address whose account deletion is still pending
and allow it to create a fresh account once removal completes. The account now
records that moment as ``User.deletionScheduledFor``: the deletion request time
plus the 30-day window. The field is owner-visible only and stays null until the
owner requests deletion (C-001 revision 20, FEAT-015, Screen 24).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0025_user_deletion_scheduled_for"
down_revision: str | Sequence[str] | None = "0024_thread_closed_at"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("deletion_scheduled_for", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("deletion_scheduled_for")
