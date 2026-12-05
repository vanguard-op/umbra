"""Persist safety holds and keep reports after reporter deletion.

Revision ID: 0014_message_holds
Revises: 0013_memory_source_message
Create Date: 2026-12-05

FEAT-011 adds MessageHold so a withheld message carries its risk class, score,
reason, and review state; a message gains the ``held`` and ``blocked`` delivery
states. FEAT-010 makes a report outlive its reporter: the account link is cleared
with ``SET NULL`` while the pseudonymous ``reporterRef`` stays, and a safety-check
case records its ``source`` and the ``holdId`` it reviews (NFR-036).
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa

from alembic import op

revision: str = "0014_message_holds"
down_revision: str | Sequence[str] | None = "0013_memory_source_message"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

def upgrade() -> None:
    op.create_table(
        "message_holds",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("message_id", sa.String(length=36), nullable=False),
        sa.Column(
            "category",
            sa.Enum(
                "self_harm",
                "violence",
                "sexual",
                "coercion",
                "unclassified",
                name="message_hold_category",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("severity", sa.Float(), nullable=True),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "held",
                "cleared",
                "blocked",
                name="message_hold_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("reviewed_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "severity IS NULL OR (severity >= 0 AND severity <= 1)",
            name=op.f("ck_message_holds_severity_in_range"),
        ),
        sa.ForeignKeyConstraint(
            ["message_id"],
            ["messages.id"],
            name=op.f("fk_message_holds_message_id_messages"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by_user_id"],
            ["users.id"],
            name=op.f("fk_message_holds_reviewed_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_message_holds")),
        sa.UniqueConstraint(
            "message_id", name=op.f("uq_message_holds_message_id")
        ),
    )
    op.create_index(
        "ix_message_holds_status", "message_holds", ["status"], unique=False
    )
    op.create_index(
        "ix_message_holds_reviewed_by_user_id",
        "message_holds",
        ["reviewed_by_user_id"],
        unique=False,
    )

    # SQLite cannot alter a constraint in place, so batch mode recreates the
    # table from its reflected definition; PostgreSQL applies the same change
    # as ALTER statements. The stored column type is unchanged, so only the
    # check constraint is replaced.
    with op.batch_alter_table("messages", schema=None) as batch_op:
        batch_op.drop_constraint("message_status", type_="check")
        batch_op.create_check_constraint(
            "message_status",
            "status IN ('sent', 'delivered', 'failed', 'held', 'blocked')",
        )

    with op.batch_alter_table("reports", schema=None) as batch_op:
        batch_op.drop_constraint("report_category", type_="check")
        batch_op.drop_constraint(
            "fk_reports_reporter_user_id_users", type_="foreignkey"
        )
        batch_op.alter_column(
            "reporter_user_id",
            existing_type=sa.String(length=36),
            nullable=True,
        )
        batch_op.add_column(
            sa.Column("reporter_ref", sa.String(length=36), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "source",
                sa.String(length=12),
                nullable=False,
                server_default=sa.text("'user'"),
            )
        )
        batch_op.add_column(sa.Column("hold_id", sa.String(length=36), nullable=True))
        batch_op.create_check_constraint(
            "report_category",
            "category IN ('harassment', 'impersonation', 'sexual', 'self_harm', "
            "'spam', 'privacy', 'safety')",
        )
        batch_op.create_check_constraint(
            "report_source",
            "source IN ('user', 'safety_check')",
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_reports_reporter_user_id_users"),
            "users",
            ["reporter_user_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_reports_hold_id_message_holds"),
            "message_holds",
            ["hold_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            batch_op.f("ix_reports_reporter_ref"), ["reporter_ref"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_reports_hold_id"), ["hold_id"], unique=False
        )

    # Existing reports predate reporterRef. Mint one stable pseudonymous value
    # per row, then drop the transitional default on the new source column.
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("SELECT id FROM reports WHERE reporter_ref IS NULL")
    ).fetchall()
    for row in rows:
        connection.execute(
            sa.text("UPDATE reports SET reporter_ref = :ref WHERE id = :id"),
            {"ref": str(uuid4()), "id": row.id},
        )
    with op.batch_alter_table("reports", schema=None) as batch_op:
        batch_op.alter_column(
            "source",
            existing_type=sa.String(length=12),
            server_default=None,
        )


def downgrade() -> None:
    with op.batch_alter_table("reports", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_reports_hold_id"))
        batch_op.drop_index(batch_op.f("ix_reports_reporter_ref"))
        batch_op.drop_constraint(
            batch_op.f("fk_reports_hold_id_message_holds"), type_="foreignkey"
        )
        batch_op.drop_constraint(
            batch_op.f("fk_reports_reporter_user_id_users"), type_="foreignkey"
        )
        batch_op.drop_constraint("report_source", type_="check")
        batch_op.drop_constraint("report_category", type_="check")
        batch_op.drop_column("hold_id")
        batch_op.drop_column("source")
        batch_op.drop_column("reporter_ref")
        batch_op.alter_column(
            "reporter_user_id",
            existing_type=sa.String(length=36),
            nullable=False,
        )
        batch_op.create_check_constraint(
            "report_category",
            "category IN ('harassment', 'impersonation', 'sexual', 'self_harm', "
            "'spam', 'privacy')",
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_reports_reporter_user_id_users"),
            "users",
            ["reporter_user_id"],
            ["id"],
            ondelete="CASCADE",
        )

    with op.batch_alter_table("messages", schema=None) as batch_op:
        batch_op.drop_constraint("message_status", type_="check")
        batch_op.create_check_constraint(
            "message_status",
            "status IN ('sent', 'delivered', 'failed')",
        )

    op.drop_index(
        "ix_message_holds_reviewed_by_user_id", table_name="message_holds"
    )
    op.drop_index("ix_message_holds_status", table_name="message_holds")
    op.drop_table("message_holds")
