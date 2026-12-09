"""Create the digest and digest-item tables.

Revision ID: 0022_digests
Revises: 0021_message_memory_outcome
Create Date: 2026-12-09

FEAT-012 gives the owner an in-app digest of the period's activity. Digest
records the period, the build time, the delivery state, and when the last allowed
channel accepted it; DigestItem names one resolved thread, executed action,
waiting approval, or unfinished piece of work by identifier so the client reads
the live text from its target (C-001 revision 17, Screen 27). A digest and its
items stay readable for 90 days under NFR-042, so the owner deletion cascades
while the history itself is removed by the retention worker.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0022_digests"
down_revision: str | Sequence[str] | None = "0021_message_memory_outcome"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "digests",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "state",
            sa.Enum(
                "held",
                "delivered",
                "failed",
                name="digest_state",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_digests_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_digests")),
    )
    op.create_index(
        "ix_digests_user_id_period_end",
        "digests",
        ["user_id", "period_end"],
        unique=False,
    )

    op.create_table(
        "digest_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("digest_id", sa.String(length=36), nullable=False),
        sa.Column(
            "category",
            sa.Enum(
                "resolved_thread",
                "executed_action",
                "pending_approval",
                "unfinished",
                name="digest_item_category",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "target_type",
            sa.Enum(
                "thread",
                "action",
                name="digest_target_type",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("target_id", sa.String(length=36), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["digest_id"],
            ["digests.id"],
            name=op.f("fk_digest_items_digest_id_digests"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_digest_items")),
        sa.UniqueConstraint(
            "digest_id",
            "category",
            "target_type",
            "target_id",
            name="uq_digest_items_digest_target",
        ),
    )
    op.create_index(
        "ix_digest_items_digest_id",
        "digest_items",
        ["digest_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_digest_items_digest_id", table_name="digest_items")
    op.drop_table("digest_items")
    op.drop_index("ix_digests_user_id_period_end", table_name="digests")
    op.drop_table("digests")
