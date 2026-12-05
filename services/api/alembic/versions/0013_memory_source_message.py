"""Add the ShadowMemory source-message link.

Revision ID: 0013_memory_source_message
Revises: 0012_memory_vector_index
Create Date: 2026-12-05

FEAT-002 splits the source-removal behavior: deleting the source message keeps
the statement and clears only the message link, while deleting the thread clears
both source links. Both foreign keys therefore use ``SET NULL``. Existing rows
keep a null link.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0013_memory_source_message"
down_revision: str | Sequence[str] | None = "0012_memory_vector_index"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # SQLite cannot add a foreign key to an existing table, so batch mode
    # recreates the table from its reflected definition while PostgreSQL applies
    # the ALTER statements directly.
    with op.batch_alter_table("shadow_memories", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("source_message_id", sa.String(length=36), nullable=True)
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_shadow_memories_source_message_id_messages"),
            "messages",
            ["source_message_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            batch_op.f("ix_shadow_memories_source_message_id"),
            ["source_message_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("shadow_memories", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_shadow_memories_source_message_id"))
        batch_op.drop_constraint(
            batch_op.f("fk_shadow_memories_source_message_id_messages"),
            type_="foreignkey",
        )
        batch_op.drop_column("source_message_id")
