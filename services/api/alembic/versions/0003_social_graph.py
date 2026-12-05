"""Create the friend graph tables.

Revision ID: 0003_social_graph
Revises: 0002_identity
Create Date: 2026-12-05

Friendship, Invite, FriendGroup, FriendGroupMember, and Block from
``docs/Umbra/schema.md``. Invites resolve into at most one friendship; a group
member appears once per group; a block is unique per pair.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_social_graph"
down_revision: str | Sequence[str] | None = "0002_identity"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "friendships",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("requester_id", sa.String(length=36), nullable=False),
        sa.Column("addressee_id", sa.String(length=36), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "accepted",
                "declined",
                "revoked",
                "blocked",
                name="friendship_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "shadow_consent",
            sa.Enum(
                "none",
                "one_time",
                "persistent",
                name="shadow_consent",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "requester_id <> addressee_id",
            name=op.f("ck_friendships_distinct_parties"),
        ),
        sa.ForeignKeyConstraint(
            ["addressee_id"],
            ["users.id"],
            name=op.f("fk_friendships_addressee_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["requester_id"],
            ["users.id"],
            name=op.f("fk_friendships_requester_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_friendships")),
        sa.UniqueConstraint(
            "requester_id",
            "addressee_id",
            name="uq_friendships_requester_addressee",
        ),
    )
    op.create_index("ix_friendships_addressee_id", "friendships", ["addressee_id"], unique=False)
    op.create_index("ix_friendships_status", "friendships", ["status"], unique=False)

    op.create_table(
        "invites",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("invited_email", sa.String(length=320), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "resolved",
                "expired",
                "revoked",
                name="invite_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("friendship_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["friendship_id"],
            ["friendships.id"],
            name=op.f("fk_invites_friendship_id_friendships"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name=op.f("fk_invites_owner_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invites")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_invites_token_hash")),
    )
    op.create_index("ix_invites_owner_id", "invites", ["owner_id"], unique=False)
    op.create_index(
        "ix_invites_status_expires_at",
        "invites",
        ["status", "expires_at"],
        unique=False,
    )

    op.create_table(
        "friend_groups",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=60), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name=op.f("fk_friend_groups_owner_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_friend_groups")),
    )
    op.create_index("ix_friend_groups_owner_id", "friend_groups", ["owner_id"], unique=False)

    op.create_table(
        "friend_group_members",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("group_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["group_id"],
            ["friend_groups.id"],
            name=op.f("fk_friend_group_members_group_id_friend_groups"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_friend_group_members_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_friend_group_members")),
        sa.UniqueConstraint(
            "group_id", "user_id", name="uq_friend_group_members_group_user"
        ),
    )
    op.create_index(
        "ix_friend_group_members_user_id",
        "friend_group_members",
        ["user_id"],
        unique=False,
    )

    op.create_table(
        "blocks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("blocked_user_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("user_id <> blocked_user_id", name=op.f("ck_blocks_distinct_parties")),
        sa.ForeignKeyConstraint(
            ["blocked_user_id"],
            ["users.id"],
            name=op.f("fk_blocks_blocked_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_blocks_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_blocks")),
        sa.UniqueConstraint("user_id", "blocked_user_id", name="uq_blocks_user_blocked_user"),
    )
    op.create_index("ix_blocks_blocked_user_id", "blocks", ["blocked_user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_blocks_blocked_user_id", table_name="blocks")
    op.drop_table("blocks")
    op.drop_index("ix_friend_group_members_user_id", table_name="friend_group_members")
    op.drop_table("friend_group_members")
    op.drop_index("ix_friend_groups_owner_id", table_name="friend_groups")
    op.drop_table("friend_groups")
    op.drop_index("ix_invites_status_expires_at", table_name="invites")
    op.drop_index("ix_invites_owner_id", table_name="invites")
    op.drop_table("invites")
    op.drop_index("ix_friendships_status", table_name="friendships")
    op.drop_index("ix_friendships_addressee_id", table_name="friendships")
    op.drop_table("friendships")
