"""Add the owner time zone.

Revision ID: 0014_user_time_zone
Revises: 0013_memory_source_message
Create Date: 2026-12-05

C-001 revision 3 adds ``User.timeZone`` (FEAT-001, FEAT-005, FEAT-012). The
column is required; existing accounts start at Etc/UTC until Profile Setup or
Settings records the device zone.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0014_user_time_zone"
down_revision: str | Sequence[str] | None = "0013_memory_source_message"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Batch mode recreates the table on SQLite, which cannot add a NOT NULL
    # column without a default; PostgreSQL applies the ALTER directly.
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "time_zone",
                sa.String(length=64),
                nullable=False,
                server_default="Etc/UTC",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("time_zone")
