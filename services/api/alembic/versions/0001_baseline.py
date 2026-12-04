"""Establish the Phase 0 migration baseline.

Phase 0 ships the connection and migration harness only; entity tables arrive with
the features that own them in later phases. This revision gives the deployed
database a version row and lets ``upgrade head`` and ``downgrade base`` round-trip
against the Compose database.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-04
"""

from __future__ import annotations

from collections.abc import Sequence

revision: str = "0001_baseline"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Start the migration history; no schema objects exist yet."""


def downgrade() -> None:
    """Return the database to an empty migration history."""
