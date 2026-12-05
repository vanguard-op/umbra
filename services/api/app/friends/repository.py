"""Async SQLAlchemy access for the friend graph (C-001; FEAT-003).

Every query that returns an owner-scoped resource filters by the caller's
identifier in SQL. Reads of the account table are limited to the counterpart
projection the social screens declare, and the only policy-table read is the
guard that refuses to delete a group still used as a policy scope.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import and_, delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.friends.models import Block, FriendGroup, FriendGroupMember, Friendship, Invite
from app.friends.pagination import decode_cursor
from app.persistence.models.enums import (
    FriendshipStatus,
    InviteStatus,
    PolicyScopeType,
    ShadowConsent,
    UserStatus,
)
from app.persistence.models.identity import User
from app.persistence.models.policy import PolicyRule


def _apply_cursor(
    statement: object,
    *,
    timestamp_column: object,
    identifier_column: object,
    cursor: str | None,
) -> object:
    if cursor is None:
        return statement
    timestamp, identifier = decode_cursor(cursor)
    return statement.where(
        or_(
            timestamp_column < timestamp,
            and_(timestamp_column == timestamp, identifier_column < identifier),
        )
    )


async def get_user(session: AsyncSession, user_id: str) -> User | None:
    return await session.get(User, user_id)


async def get_active_user(session: AsyncSession, user_id: str) -> User | None:
    """Return an account that still exists and has not been deleted."""
    user = await session.get(User, user_id)
    if user is None or user.status == UserStatus.DELETED:
        return None
    return user


async def get_users(session: AsyncSession, user_ids: set[str]) -> dict[str, User]:
    if not user_ids:
        return {}
    rows = (await session.scalars(select(User).where(User.id.in_(user_ids)))).all()
    return {user.id: user for user in rows}


async def get_friendship_for_participant(
    session: AsyncSession, *, friendship_id: str, user_id: str
) -> Friendship | None:
    return await session.scalar(
        select(Friendship).where(
            Friendship.id == friendship_id,
            or_(
                Friendship.requester_id == user_id,
                Friendship.addressee_id == user_id,
            ),
        )
    )


async def find_friendship_direction(
    session: AsyncSession, requester_id: str, addressee_id: str
) -> Friendship | None:
    return await session.scalar(
        select(Friendship).where(
            Friendship.requester_id == requester_id,
            Friendship.addressee_id == addressee_id,
        )
    )


async def find_friendship_between(
    session: AsyncSession, first_user_id: str, second_user_id: str
) -> Friendship | None:
    return await session.scalar(
        select(Friendship)
        .where(
            or_(
                and_(
                    Friendship.requester_id == first_user_id,
                    Friendship.addressee_id == second_user_id,
                ),
                and_(
                    Friendship.requester_id == second_user_id,
                    Friendship.addressee_id == first_user_id,
                ),
            )
        )
        .order_by(Friendship.created_at.desc(), Friendship.id.desc())
        .limit(1)
    )


async def list_friendships(
    session: AsyncSession,
    *,
    user_id: str,
    status: FriendshipStatus | None,
    cursor: str | None,
    limit: int,
) -> list[Friendship]:
    statement = (
        select(Friendship)
        .where(
            or_(
                Friendship.requester_id == user_id,
                Friendship.addressee_id == user_id,
            )
        )
        .order_by(Friendship.created_at.desc(), Friendship.id.desc())
        .limit(limit + 1)
    )
    if status is not None:
        statement = statement.where(Friendship.status == status)
    statement = _apply_cursor(
        statement,
        timestamp_column=Friendship.created_at,
        identifier_column=Friendship.id,
        cursor=cursor,
    )
    return list((await session.scalars(statement)).all())


async def add_friendship(
    session: AsyncSession,
    *,
    requester_id: str,
    addressee_id: str,
    status: FriendshipStatus,
    shadow_consent: ShadowConsent,
    created_at: datetime,
) -> Friendship:
    friendship = Friendship(
        requester_id=requester_id,
        addressee_id=addressee_id,
        status=status,
        shadow_consent=shadow_consent,
        created_at=created_at,
    )
    session.add(friendship)
    await session.flush()
    return friendship


async def get_invite_by_hash(
    session: AsyncSession, token_hash: str, *, for_update: bool = False
) -> Invite | None:
    statement = select(Invite).where(Invite.token_hash == token_hash)
    if for_update:
        # A resolution holds the row so two recipients cannot both consume it.
        statement = statement.with_for_update()
    return await session.scalar(statement)


async def expire_invites(
    session: AsyncSession, *, now: datetime, owner_id: str | None = None
) -> None:
    statement = (
        update(Invite)
        .where(Invite.status == InviteStatus.PENDING, Invite.expires_at <= now)
        .values(status=InviteStatus.EXPIRED)
    )
    if owner_id is not None:
        statement = statement.where(Invite.owner_id == owner_id)
    await session.execute(statement)


async def list_invites(
    session: AsyncSession,
    *,
    owner_id: str,
    status: InviteStatus | None,
    cursor: str | None,
    limit: int,
) -> list[Invite]:
    statement = (
        select(Invite)
        .where(Invite.owner_id == owner_id)
        .order_by(Invite.created_at.desc(), Invite.id.desc())
        .limit(limit + 1)
    )
    if status is not None:
        statement = statement.where(Invite.status == status)
    statement = _apply_cursor(
        statement,
        timestamp_column=Invite.created_at,
        identifier_column=Invite.id,
        cursor=cursor,
    )
    return list((await session.scalars(statement)).all())


async def add_invite(
    session: AsyncSession,
    *,
    owner_id: str,
    token_hash: str,
    invited_email: str | None,
    created_at: datetime,
    expires_at: datetime,
) -> Invite:
    invite = Invite(
        owner_id=owner_id,
        token_hash=token_hash,
        invited_email=invited_email,
        status=InviteStatus.PENDING,
        created_at=created_at,
        expires_at=expires_at,
    )
    session.add(invite)
    await session.flush()
    return invite


async def get_group_for_owner(
    session: AsyncSession, *, group_id: str, owner_id: str
) -> FriendGroup | None:
    return await session.scalar(
        select(FriendGroup).where(
            FriendGroup.id == group_id,
            FriendGroup.owner_id == owner_id,
        )
    )


async def list_groups(
    session: AsyncSession, *, owner_id: str, cursor: str | None, limit: int
) -> list[FriendGroup]:
    statement = (
        select(FriendGroup)
        .where(FriendGroup.owner_id == owner_id)
        .order_by(FriendGroup.created_at.desc(), FriendGroup.id.desc())
        .limit(limit + 1)
    )
    statement = _apply_cursor(
        statement,
        timestamp_column=FriendGroup.created_at,
        identifier_column=FriendGroup.id,
        cursor=cursor,
    )
    return list((await session.scalars(statement)).all())


async def add_group(
    session: AsyncSession, *, owner_id: str, name: str, created_at: datetime
) -> FriendGroup:
    group = FriendGroup(owner_id=owner_id, name=name, created_at=created_at)
    session.add(group)
    await session.flush()
    return group


async def policy_rules_using_group(session: AsyncSession, group_id: str) -> bool:
    statement = (
        select(PolicyRule.id)
        .where(
            PolicyRule.scope_type == PolicyScopeType.GROUP,
            PolicyRule.scope_id == group_id,
        )
        .limit(1)
    )
    return await session.scalar(statement) is not None


async def delete_group(session: AsyncSession, group: FriendGroup) -> None:
    await session.execute(delete(FriendGroupMember).where(FriendGroupMember.group_id == group.id))
    await session.execute(delete(FriendGroup).where(FriendGroup.id == group.id))


async def list_group_members(
    session: AsyncSession, *, group_id: str, cursor: str | None, limit: int
) -> list[FriendGroupMember]:
    statement = (
        select(FriendGroupMember)
        .where(FriendGroupMember.group_id == group_id)
        .order_by(FriendGroupMember.added_at.desc(), FriendGroupMember.id.desc())
        .limit(limit + 1)
    )
    statement = _apply_cursor(
        statement,
        timestamp_column=FriendGroupMember.added_at,
        identifier_column=FriendGroupMember.id,
        cursor=cursor,
    )
    return list((await session.scalars(statement)).all())


async def get_group_member(
    session: AsyncSession, *, group_id: str, user_id: str
) -> FriendGroupMember | None:
    return await session.scalar(
        select(FriendGroupMember).where(
            FriendGroupMember.group_id == group_id,
            FriendGroupMember.user_id == user_id,
        )
    )


async def add_group_member(
    session: AsyncSession, *, group_id: str, user_id: str, added_at: datetime
) -> FriendGroupMember:
    member = FriendGroupMember(group_id=group_id, user_id=user_id, added_at=added_at)
    session.add(member)
    await session.flush()
    return member


async def delete_group_member(session: AsyncSession, member: FriendGroupMember) -> None:
    await session.execute(delete(FriendGroupMember).where(FriendGroupMember.id == member.id))


async def get_block_for_owner(
    session: AsyncSession, *, block_id: str, user_id: str
) -> Block | None:
    return await session.scalar(
        select(Block).where(Block.id == block_id, Block.user_id == user_id)
    )


async def get_block_between(
    session: AsyncSession, *, user_id: str, blocked_user_id: str
) -> Block | None:
    return await session.scalar(
        select(Block).where(
            Block.user_id == user_id,
            Block.blocked_user_id == blocked_user_id,
        )
    )


async def list_blocks(
    session: AsyncSession, *, user_id: str, cursor: str | None, limit: int
) -> list[Block]:
    statement = (
        select(Block)
        .where(Block.user_id == user_id)
        .order_by(Block.created_at.desc(), Block.id.desc())
        .limit(limit + 1)
    )
    statement = _apply_cursor(
        statement,
        timestamp_column=Block.created_at,
        identifier_column=Block.id,
        cursor=cursor,
    )
    return list((await session.scalars(statement)).all())


async def add_block(
    session: AsyncSession, *, user_id: str, blocked_user_id: str, created_at: datetime
) -> Block:
    block = Block(user_id=user_id, blocked_user_id=blocked_user_id, created_at=created_at)
    session.add(block)
    await session.flush()
    return block


async def delete_block(session: AsyncSession, block: Block) -> None:
    await session.execute(delete(Block).where(Block.id == block.id))


async def clear_friendship_consent(
    session: AsyncSession, *, first_user_id: str, second_user_id: str
) -> None:
    """A block supersedes any consent the pair had granted."""
    await session.execute(
        update(Friendship)
        .where(
            or_(
                and_(
                    Friendship.requester_id == first_user_id,
                    Friendship.addressee_id == second_user_id,
                ),
                and_(
                    Friendship.requester_id == second_user_id,
                    Friendship.addressee_id == first_user_id,
                ),
            )
        )
        .values(shadow_consent=ShadowConsent.NONE)
    )
