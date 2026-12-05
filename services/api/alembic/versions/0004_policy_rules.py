"""Create the policy rule table.

Revision ID: 0004_policy_rules
Revises: 0003_social_graph
Create Date: 2026-12-05

PolicyRule from ``docs/Umbra/schema.md``. ``scope_id`` is present exactly when
the scope is not global, and the approval window is at least one minute when set.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_policy_rules"
down_revision: str | Sequence[str] | None = "0003_social_graph"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "policy_rules",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column(
            "scope_type",
            sa.Enum(
                "global",
                "category",
                "relationship",
                "group",
                name="policy_scope_type",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("scope_id", sa.String(length=36), nullable=True),
        sa.Column(
            "action_category",
            sa.Enum(
                "messaging",
                "scheduling",
                "purchases",
                "data_sharing",
                name="action_category",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "decision",
            sa.Enum(
                "allow",
                "ask",
                "block",
                name="policy_decision",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("spend_limit_cents", sa.Integer(), nullable=True),
        sa.Column("quiet_start", sa.String(length=8), nullable=True),
        sa.Column("quiet_end", sa.String(length=8), nullable=True),
        sa.Column("approval_window_minutes", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(scope_type IN ('global', 'category') AND scope_id IS NULL) "
            "OR (scope_type IN ('relationship', 'group') AND scope_id IS NOT NULL)",
            name=op.f("ck_policy_rules_scope_id_matches_scope_type"),
        ),
        sa.CheckConstraint(
            "approval_window_minutes IS NULL OR approval_window_minutes >= 1",
            name=op.f("ck_policy_rules_approval_window_positive"),
        ),
        sa.CheckConstraint(
            "spend_limit_cents IS NULL OR spend_limit_cents >= 0",
            name=op.f("ck_policy_rules_spend_limit_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_policy_rules_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_policy_rules")),
    )
    op.create_index(
        "ix_policy_rules_scope",
        "policy_rules",
        ["user_id", "scope_type", "scope_id", "action_category"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_policy_rules_scope", table_name="policy_rules")
    op.drop_table("policy_rules")
