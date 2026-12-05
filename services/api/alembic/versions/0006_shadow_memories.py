"""Create the shadow memory table.

Revision ID: 0006_shadow_memories
Revises: 0005_conversations
Create Date: 2026-12-05

ShadowMemory from ``docs/Umbra/schema.md``. Confidence is bounded to [0, 1]; a
source thread that disappears leaves the memory without a source.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006_shadow_memories"
down_revision: str | Sequence[str] | None = "0005_conversations"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "shadow_memories",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("shadow_id", sa.String(length=36), nullable=False),
        sa.Column(
            "kind",
            sa.Enum(
                "preference",
                "boundary",
                "relationship",
                "fact",
                name="memory_kind",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("content", sa.String(length=500), nullable=False),
        sa.Column("source_thread_id", sa.String(length=36), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "proposed",
                "active",
                "corrected",
                "deleted",
                name="memory_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name=op.f("ck_shadow_memories_confidence_between_zero_and_one"),
        ),
        sa.ForeignKeyConstraint(
            ["shadow_id"],
            ["shadows.id"],
            name=op.f("fk_shadow_memories_shadow_id_shadows"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_thread_id"],
            ["threads.id"],
            name=op.f("fk_shadow_memories_source_thread_id_threads"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shadow_memories")),
    )
    op.create_index(
        "ix_shadow_memories_shadow_status",
        "shadow_memories",
        ["shadow_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_shadow_memories_source_thread_id",
        "shadow_memories",
        ["source_thread_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_shadow_memories_source_thread_id", table_name="shadow_memories")
    op.drop_index("ix_shadow_memories_shadow_status", table_name="shadow_memories")
    op.drop_table("shadow_memories")
