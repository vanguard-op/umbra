"""Carry the Shadow voice adjustments and one voice override per friend.

Revision ID: 0023_friendship_voice
Revises: 0022_digests
Create Date: 2026-12-09

FEAT-013 lets the owner set the shadow's tone preset, formality, reply length,
and emoji use, and give one friend a voice of their own. Shadow rows gain the
three adjustments with the specification defaults (neutral, balanced, sparing);
friendship_voices keeps at most one override per owner and friendship, visible
only to the owner it belongs to (C-001 revision 16, Screens 8, 9, and 18).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0023_friendship_voice"
down_revision: str | Sequence[str] | None = "0022_digests"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_FORMALITY_VALUES = ("casual", "neutral", "formal")
_REPLY_LENGTH_VALUES = ("brief", "balanced", "detailed")
_EMOJI_USE_VALUES = ("never", "sparing", "frequent")
_TONE_VALUES = ("plain", "warm", "formal")


def _enum(
    values: tuple[str, ...], name: str, *, create_constraint: bool = True
) -> sa.Enum:
    return sa.Enum(
        *values,
        name=name,
        native_enum=False,
        create_constraint=create_constraint,
    )


def upgrade() -> None:
    with op.batch_alter_table("shadows", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "formality",
                _enum(
                    _FORMALITY_VALUES,
                    "shadow_formality",
                    create_constraint=False,
                ),
                nullable=False,
                server_default="neutral",
            )
        )
        batch_op.add_column(
            sa.Column(
                "reply_length",
                _enum(
                    _REPLY_LENGTH_VALUES,
                    "reply_length",
                    create_constraint=False,
                ),
                nullable=False,
                server_default="balanced",
            )
        )
        batch_op.add_column(
            sa.Column(
                "emoji_use",
                _enum(_EMOJI_USE_VALUES, "emoji_use", create_constraint=False),
                nullable=False,
                server_default="sparing",
            )
        )
        # Spell the enum checks out so Postgres gets them too; SQLite's batch
        # table rebuild also carries them into the recreated table.
        batch_op.create_check_constraint(
            "shadow_formality",
            "formality IN ('casual', 'neutral', 'formal')",
        )
        batch_op.create_check_constraint(
            "reply_length",
            "reply_length IN ('brief', 'balanced', 'detailed')",
        )
        batch_op.create_check_constraint(
            "emoji_use",
            "emoji_use IN ('never', 'sparing', 'frequent')",
        )

    op.create_table(
        "friendship_voices",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("friendship_id", sa.String(length=36), nullable=False),
        sa.Column("tone", _enum(_TONE_VALUES, "shadow_tone"), nullable=False),
        sa.Column(
            "formality",
            _enum(_FORMALITY_VALUES, "shadow_formality"),
            nullable=False,
        ),
        sa.Column(
            "reply_length",
            _enum(_REPLY_LENGTH_VALUES, "reply_length"),
            nullable=False,
        ),
        sa.Column("emoji_use", _enum(_EMOJI_USE_VALUES, "emoji_use"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["friendship_id"],
            ["friendships.id"],
            name=op.f("fk_friendship_voices_friendship_id_friendships"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_friendship_voices_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_friendship_voices")),
        sa.UniqueConstraint(
            "user_id",
            "friendship_id",
            name="uq_friendship_voices_user_friendship",
        ),
    )
    op.create_index(
        "ix_friendship_voices_friendship_id",
        "friendship_voices",
        ["friendship_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_friendship_voices_friendship_id", table_name="friendship_voices")
    op.drop_table("friendship_voices")
    with op.batch_alter_table("shadows", schema=None) as batch_op:
        # SQLite reflects the enum CHECK constraints into the recreated table, and
        # a constraint that still names a dropped column breaks the batch rebuild.
        batch_op.drop_constraint("emoji_use", type_="check")
        batch_op.drop_constraint("reply_length", type_="check")
        batch_op.drop_constraint("shadow_formality", type_="check")
        batch_op.drop_column("emoji_use")
        batch_op.drop_column("reply_length")
        batch_op.drop_column("formality")
