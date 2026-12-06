"""Add action parameters, immutable versions, and the new lifecycle values.

Revision ID: 0017_action_plan_versions
Revises: 0016_connections
Create Date: 2026-12-06

C-001 revision 11 and ``docs/Umbra/schema.md``: an Action carries its category
``parameters`` and the immutable ``versions`` the owner decided. A purchase targets
Stripe, and a purchase waiting on strong customer authentication holds in
``authenticating`` (FEAT-006, FEAT-007, FEAT-008).

Existing rows predate plan parameters and versions. The migration backfills one
proposed version from the values each row already holds and an empty payload, so
nothing an owner or shadow recorded is lost.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision: str = "0017_action_plan_versions"
down_revision: str | Sequence[str] | None = "0016_connections"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_STATUS_VALUES = (
    "proposed",
    "approved",
    "authenticating",
    "denied",
    "executed",
    "failed",
    "undone",
    "cancelled",
)
_OLD_STATUS_VALUES = (
    "proposed",
    "approved",
    "denied",
    "executed",
    "failed",
    "undone",
    "cancelled",
)
_TARGET_VALUES = ("email", "calendar", "stripe", "none")
_OLD_TARGET_VALUES = ("email", "calendar", "none")


def _status_clause(values: Sequence[str]) -> str:
    listed = ", ".join(f"'{value}'" for value in values)
    return f"status IN ({listed})"


def _target_clause(values: Sequence[str]) -> str:
    listed = ", ".join(f"'{value}'" for value in values)
    return f"target_service IN ({listed})"


def _utc_timestamp(value: object) -> str:
    """Return the stored creation time as an ISO-8601 UTC instant."""
    if isinstance(value, datetime):
        moment = value
    else:
        moment = datetime.fromisoformat(str(value))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def upgrade() -> None:
    op.add_column("actions", sa.Column("parameters", sa.JSON(), nullable=True))
    op.add_column("actions", sa.Column("versions", sa.JSON(), nullable=True))

    actions = sa.table(
        "actions",
        sa.column("id", sa.String(length=36)),
        sa.column("description", sa.String(length=500)),
        sa.column("cost_cents", sa.Integer()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("parameters", sa.JSON()),
        sa.column("versions", sa.JSON()),
    )
    bind = op.get_bind()
    rows = bind.execute(
        sa.select(
            actions.c.id,
            actions.c.description,
            actions.c.cost_cents,
            actions.c.created_at,
        )
    ).mappings()
    for row in rows:
        parameters: dict[str, object] = {}
        versions = [
            {
                "versionNumber": 1,
                "source": "proposed",
                "description": row["description"],
                "parameters": parameters,
                "costCents": row["cost_cents"],
                "createdAt": _utc_timestamp(row["created_at"]),
            }
        ]
        bind.execute(
            actions.update()
            .where(actions.c.id == row["id"])
            .values(parameters=parameters, versions=versions)
        )

    with op.batch_alter_table("actions") as batch:
        batch.alter_column("parameters", existing_type=sa.JSON(), nullable=False)
        batch.alter_column("versions", existing_type=sa.JSON(), nullable=False)
        batch.alter_column(
            "status",
            existing_type=sa.String(length=9),
            type_=sa.String(length=14),
            existing_nullable=False,
        )
        batch.alter_column(
            "target_service",
            existing_type=sa.String(length=8),
            type_=sa.String(length=8),
            existing_nullable=False,
        )
        batch.drop_constraint(op.f("ck_actions_action_status"), type_="check")
        batch.create_check_constraint(
            op.f("ck_actions_action_status"), _status_clause(_STATUS_VALUES)
        )
        batch.drop_constraint(op.f("ck_actions_target_service"), type_="check")
        batch.create_check_constraint(
            op.f("ck_actions_target_service"), _target_clause(_TARGET_VALUES)
        )


def downgrade() -> None:
    op.execute("UPDATE actions SET status = 'failed' WHERE status = 'authenticating'")
    op.execute("UPDATE actions SET target_service = 'none' WHERE target_service = 'stripe'")
    with op.batch_alter_table("actions") as batch:
        batch.drop_constraint(op.f("ck_actions_action_status"), type_="check")
        batch.create_check_constraint(
            op.f("ck_actions_action_status"), _status_clause(_OLD_STATUS_VALUES)
        )
        batch.drop_constraint(op.f("ck_actions_target_service"), type_="check")
        batch.create_check_constraint(
            op.f("ck_actions_target_service"), _target_clause(_OLD_TARGET_VALUES)
        )
        batch.alter_column(
            "status",
            existing_type=sa.String(length=14),
            type_=sa.String(length=9),
            existing_nullable=False,
        )
        batch.alter_column(
            "target_service",
            existing_type=sa.String(length=8),
            type_=sa.String(length=8),
            existing_nullable=False,
        )
        batch.drop_column("versions")
        batch.drop_column("parameters")
