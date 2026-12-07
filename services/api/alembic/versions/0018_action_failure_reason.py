"""Add the plain-language failure reason to a failed action.

Revision ID: 0018_action_failure_reason
Revises: 0017_action_plan_versions
Create Date: 2026-12-07

C-001 revision 12 and ``docs/Umbra/schema.md``: a failed action carries one
``failure_reason`` the owner reads on Action Detail, written by the executor
and never copied from a provider response body, token, or card datum (FEAT-006,
FEAT-008, Screen 16).

Existing rows stay null: the reason is only known for a failure the executor
observed after this revision, and the column is nullable so no historical action
is given an invented one.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0018_action_failure_reason"
down_revision: str | Sequence[str] | None = "0017_action_plan_versions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "actions", sa.Column("failure_reason", sa.String(length=300), nullable=True)
    )


def downgrade() -> None:
    with op.batch_alter_table("actions") as batch:
        batch.drop_column("failure_reason")
