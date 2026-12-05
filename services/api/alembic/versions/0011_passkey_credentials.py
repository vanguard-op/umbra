"""Persist passkey credentials and allow a pending account.

Revision ID: 0011_passkey_credentials
Revises: 0010_notification_preferences
Create Date: 2026-12-05

PasskeyCredential from ``docs/Umbra/schema.md`` (FEAT-001, NFR-013). The table
replaces the session-cache directory so a cache flush no longer loses a passkey,
and ``users.age_attested_at`` becomes nullable so an account can exist in the
``pending`` state before its adult attestation is recorded. The credential is
removed with the account (NFR-031).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0011_passkey_credentials"
down_revision: str | Sequence[str] | None = "0010_notification_preferences"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "age_attested_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=True,
        )

    op.create_table(
        "passkey_credentials",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("credential_id", sa.String(length=2048), nullable=False),
        sa.Column("public_key", sa.String(length=2048), nullable=False),
        sa.Column("signature_counter", sa.Integer(), nullable=False),
        sa.Column("transports", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "signature_counter >= 0",
            name=op.f("ck_passkey_credentials_counter_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_passkey_credentials_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_passkey_credentials")),
        sa.UniqueConstraint(
            "credential_id",
            name=op.f("uq_passkey_credentials_credential_id"),
        ),
    )
    op.create_index(
        "ix_passkey_credentials_user_id",
        "passkey_credentials",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_passkey_credentials_user_id", table_name="passkey_credentials")
    op.drop_table("passkey_credentials")

    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "age_attested_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
        )
