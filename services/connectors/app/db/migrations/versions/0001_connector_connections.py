"""Create the connector connection table.

Revision ID: 0001_connector_connections
Revises:
Create Date: 2026-12-06

Connection from ``docs/Umbra/schema.md`` (FEAT-006, C-006). The table carries
metadata and the opaque vault reference only; no token, code, or ciphertext
column exists. ``token_ref`` is nullable because revocation clears it in the
same committed update that records ``revoked_at`` (NFR-035).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_connector_connections"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "connector_connections",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column(
            "provider",
            sa.Enum(
                "google",
                "microsoft",
                "stripe",
                name="connector_connection_provider",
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
                name="connector_connection_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("token_ref", sa.String(length=255), nullable=True),
        sa.Column("connected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_connector_connections")),
    )
    op.create_index(
        op.f("ix_connector_connections_user_id"),
        "connector_connections",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_connector_connections_user_connected_at",
        "connector_connections",
        ["user_id", "connected_at", "id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_connector_connections_user_connected_at",
        table_name="connector_connections",
    )
    op.drop_index(
        op.f("ix_connector_connections_user_id"),
        table_name="connector_connections",
    )
    op.drop_table("connector_connections")
