"""Create the thread proposal table.

Revision ID: 0026_thread_proposals
Revises: 0025_user_deletion_scheduled_for
Create Date: 2026-12-09

FEAT-004 makes the owner's shadow propose a friend thread before anything is
sent. A proposal names the owner, the friendship that scopes it, the recipient,
and the draft opening message, and moves from proposed to confirmed or
cancelled; a confirmed row names the thread it opened (C-001 revision 21,
Screen 8).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0026_thread_proposals"
down_revision: str | Sequence[str] | None = "0025_user_deletion_scheduled_for"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "thread_proposals",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("friendship_id", sa.String(length=36), nullable=False),
        sa.Column("recipient_user_id", sa.String(length=36), nullable=False),
        sa.Column("draft_body", sa.String(length=4000), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "proposed",
                "confirmed",
                "cancelled",
                name="thread_proposal_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("thread_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["users.id"],
            name=op.f("fk_thread_proposals_owner_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["friendship_id"],
            ["friendships.id"],
            name=op.f("fk_thread_proposals_friendship_id_friendships"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["recipient_user_id"],
            ["users.id"],
            name=op.f("fk_thread_proposals_recipient_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["thread_id"],
            ["threads.id"],
            name=op.f("fk_thread_proposals_thread_id_threads"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_thread_proposals")),
    )
    op.create_index(
        "ix_thread_proposals_owner_created",
        "thread_proposals",
        ["owner_user_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_thread_proposals_friendship_id",
        "thread_proposals",
        ["friendship_id"],
        unique=False,
    )
    op.create_index(
        "ix_thread_proposals_status",
        "thread_proposals",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_thread_proposals_status", table_name="thread_proposals")
    op.drop_index("ix_thread_proposals_friendship_id", table_name="thread_proposals")
    op.drop_index("ix_thread_proposals_owner_created", table_name="thread_proposals")
    op.drop_table("thread_proposals")
