"""Widen the mirrored connection provider to include Stripe.

Revision ID: 0019_connection_stripe_provider
Revises: 0018_action_failure_reason
Create Date: 2026-12-07

C-001 and C-006 list Stripe as the purchase and refund rail, but the original
connections table constrained ``provider`` to Google and Microsoft. The
connector is the authority for every grant and for token material; this table
only keeps a mirror row when a provider lifecycle event names one. The widened
check lets such a mirror row carry the Stripe provider (FEAT-006, NFR-039).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0019_connection_stripe_provider"
down_revision: str | Sequence[str] | None = "0018_action_failure_reason"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PROVIDER_WITH_STRIPE = sa.Enum(
    "google",
    "microsoft",
    "stripe",
    name="connection_provider",
    native_enum=False,
    create_constraint=True,
)

_PROVIDER_WITHOUT_STRIPE = sa.Enum(
    "google",
    "microsoft",
    name="connection_provider",
    native_enum=False,
    create_constraint=True,
)


def upgrade() -> None:
    with op.batch_alter_table("connections", recreate="always") as batch:
        batch.alter_column(
            "provider",
            existing_type=_PROVIDER_WITHOUT_STRIPE,
            type_=_PROVIDER_WITH_STRIPE,
            existing_nullable=False,
        )


def downgrade() -> None:
    # A Stripe row is only a mirror of a grant the connector still owns; the
    # narrowed constraint cannot represent it, so the downgrade drops the mirror
    # rather than the authority (C-006).
    op.execute("DELETE FROM connections WHERE provider = 'stripe'")
    with op.batch_alter_table("connections", recreate="always") as batch:
        batch.alter_column(
            "provider",
            existing_type=_PROVIDER_WITH_STRIPE,
            type_=_PROVIDER_WITHOUT_STRIPE,
            existing_nullable=False,
        )
