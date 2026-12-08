"""Record what extraction did with the owner statement a shadow reply answers.

Revision ID: 0021_message_memory_outcome
Revises: 0020_thread_pause_causes
Create Date: 2026-12-08

FEAT-002 asks the client to tell the owner when nothing was saved and when the
reply used the profile because the memory store was unavailable. Neither was
observable from a Message, so clients guessed. The outcome now travels on the
reply that answered the statement: proposed, nothing_extracted, or limited, and
null when no extraction ran or the reply predates the property (C-001 revision
17, Screen 8).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0021_message_memory_outcome"
down_revision: str | Sequence[str] | None = "0020_thread_pause_causes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "messages", sa.Column("memory_outcome", sa.String(length=20), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("messages", "memory_outcome")
