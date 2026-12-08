"""Record every cause holding a thread, so an owner pause survives a safety review.

Revision ID: 0020_thread_pause_causes
Revises: 0019_connection_stripe_provider
Create Date: 2026-12-08

FEAT-004 lets either owner pause a thread. Before this revision a thread had one
`paused` status, so an owner pause and a safety review could not coexist and a
reviewer clearing a hold would silently resume a thread its owner had paused.
The causes are independent: delivery resumes only when the list is empty. A row
already paused carries the safety cause, which the projection reads when the
list is empty (C-001 revision 14, Screen 8).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0020_thread_pause_causes"
down_revision: str | Sequence[str] | None = "0019_connection_stripe_provider"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("threads", sa.Column("pause_causes", sa.JSON(), nullable=True))
    op.add_column(
        "threads", sa.Column("paused_by_user_id", sa.String(length=36), nullable=True)
    )
    op.add_column(
        "threads", sa.Column("paused_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.execute("UPDATE threads SET pause_causes = '[]' WHERE pause_causes IS NULL")
    with op.batch_alter_table("threads", schema=None) as batch_op:
        batch_op.alter_column("pause_causes", existing_type=sa.JSON(), nullable=False)
        batch_op.create_foreign_key(
            batch_op.f("fk_threads_paused_by_user_id_users"),
            "users",
            ["paused_by_user_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("threads", schema=None) as batch_op:
        batch_op.drop_constraint(
            batch_op.f("fk_threads_paused_by_user_id_users"), type_="foreignkey"
        )
        batch_op.drop_column("paused_at")
        batch_op.drop_column("paused_by_user_id")
        batch_op.drop_column("pause_causes")
