"""Create the conversation tables.

Revision ID: 0005_conversations
Revises: 0004_policy_rules
Create Date: 2026-12-05

Thread, ThreadParticipant, and Message from ``docs/Umbra/schema.md``. A message's
sender shape must match its sender type, and a participant appears once per
thread.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005_conversations"
down_revision: str | Sequence[str] | None = "0004_policy_rules"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "threads",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column(
            "kind",
            sa.Enum(
                "shadow_shadow",
                "owner_shadow",
                name="thread_kind",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "active",
                "paused",
                "closed",
                name="thread_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "disclosure_state",
            sa.Enum(
                "labeled",
                "acknowledged",
                name="disclosure_state",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_threads")),
    )
    op.create_index("ix_threads_last_message_at", "threads", ["last_message_at"], unique=False)
    op.create_index("ix_threads_status", "threads", ["status"], unique=False)

    op.create_table(
        "thread_participants",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("thread_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column(
            "role",
            sa.Enum(
                "owner",
                "recipient",
                "observer",
                name="participant_role",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["thread_id"],
            ["threads.id"],
            name=op.f("fk_thread_participants_thread_id_threads"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_thread_participants_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_thread_participants")),
        sa.UniqueConstraint("thread_id", "user_id", name="uq_thread_participants_thread_user"),
    )
    op.create_index(
        "ix_thread_participants_user_id",
        "thread_participants",
        ["user_id"],
        unique=False,
    )

    op.create_table(
        "messages",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("thread_id", sa.String(length=36), nullable=False),
        sa.Column(
            "sender_type",
            sa.Enum(
                "human",
                "shadow",
                "system",
                name="sender_type",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("sender_user_id", sa.String(length=36), nullable=True),
        sa.Column("sender_shadow_id", sa.String(length=36), nullable=True),
        sa.Column("body", sa.String(length=4000), nullable=False),
        sa.Column("disclosure_label", sa.String(length=120), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "sent",
                "delivered",
                "failed",
                name="message_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(sender_type = 'human' AND sender_user_id IS NOT NULL "
            "AND sender_shadow_id IS NULL) "
            "OR (sender_type = 'shadow' AND sender_shadow_id IS NOT NULL "
            "AND sender_user_id IS NULL) "
            "OR (sender_type = 'system' AND sender_user_id IS NULL "
            "AND sender_shadow_id IS NULL)",
            name=op.f("ck_messages_sender_matches_type"),
        ),
        sa.ForeignKeyConstraint(
            ["sender_shadow_id"],
            ["shadows.id"],
            name=op.f("fk_messages_sender_shadow_id_shadows"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["sender_user_id"],
            ["users.id"],
            name=op.f("fk_messages_sender_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["thread_id"],
            ["threads.id"],
            name=op.f("fk_messages_thread_id_threads"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_messages")),
    )
    op.create_index("ix_messages_sender_shadow_id", "messages", ["sender_shadow_id"], unique=False)
    op.create_index("ix_messages_sender_user_id", "messages", ["sender_user_id"], unique=False)
    op.create_index(
        "ix_messages_thread_created_at",
        "messages",
        ["thread_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_messages_thread_created_at", table_name="messages")
    op.drop_index("ix_messages_sender_user_id", table_name="messages")
    op.drop_index("ix_messages_sender_shadow_id", table_name="messages")
    op.drop_table("messages")
    op.drop_index("ix_thread_participants_user_id", table_name="thread_participants")
    op.drop_table("thread_participants")
    op.drop_index("ix_threads_status", table_name="threads")
    op.drop_index("ix_threads_last_message_at", table_name="threads")
    op.drop_table("threads")
