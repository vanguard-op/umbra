"""Create the memory vector index table.

Revision ID: 0012_memory_vector_index
Revises: 0011_passkey_credentials
Create Date: 2026-12-05

The memory vector index from ``docs/Umbra/architecture.md`` and NFR-032. Alembic
owns the store, so a service account needs no DDL rights at runtime: PostgreSQL
creates the pgvector extension and a ``vector`` column, while SQLite stores the
embedding as JSON text for the local and unit-suite path.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0012_memory_vector_index"
down_revision: str | Sequence[str] | None = "0011_passkey_credentials"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
        op.execute(
            "CREATE TABLE memory_embeddings ("
            "memory_id VARCHAR(36) NOT NULL, "
            "shadow_id VARCHAR(36) NOT NULL, "
            "kind VARCHAR(32) NOT NULL, "
            "embedding vector NOT NULL, "
            "created_at TIMESTAMP WITH TIME ZONE NOT NULL, "
            "CONSTRAINT pk_memory_embeddings PRIMARY KEY (memory_id))"
        )
    else:
        op.create_table(
            "memory_embeddings",
            sa.Column("memory_id", sa.String(length=36), nullable=False),
            sa.Column("shadow_id", sa.String(length=36), nullable=False),
            sa.Column("kind", sa.String(length=32), nullable=False),
            sa.Column("embedding", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("memory_id", name=op.f("pk_memory_embeddings")),
        )
    op.create_index(
        "ix_memory_embeddings_shadow",
        "memory_embeddings",
        ["shadow_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_memory_embeddings_shadow", table_name="memory_embeddings")
    op.drop_table("memory_embeddings")
