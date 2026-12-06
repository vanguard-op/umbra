"""Create the connection table.

Revision ID: 0016_connections
Revises: 0015_user_time_zone
Create Date: 2026-12-06

Connection from ``docs/Umbra/schema.md`` (FEAT-006, C-001). The vault reference
is nullable because owner revocation clears it in the same transaction that
records ``revoked_at`` (NFR-035).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0016_connections"
down_revision: str | Sequence[str] | None = "0015_user_time_zone"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "connections",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column(
            "provider",
            sa.Enum(
                "google",
                "microsoft",
                name="connection_provider",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("scopes", sa.String(length=500), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "active",
                "revoked",
                "error",
                name="connection_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("token_ref", sa.String(length=255), nullable=True),
        sa.Column("connected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_connections_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_connections")),
    )
    op.create_index(
        "ix_connections_user_connected_at",
        "connections",
        ["user_id", "connected_at", "id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_connections_user_connected_at", table_name="connections")
    op.drop_table("connections")
