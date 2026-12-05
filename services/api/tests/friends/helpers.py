"""Seed helpers for the friend graph tests.

The test directory is not a package, so helpers live in a plain module next to the
fixtures rather than in ``conftest`` itself.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.persistence.database import Database
from app.persistence.models.conversations import Thread, ThreadParticipant
from app.persistence.models.enums import (
    ActionCategory,
    DisclosureState,
    FriendshipStatus,
    InviteStatus,
    ParticipantRole,
    PolicyDecision,
    PolicyScopeType,
    ShadowConsent,
    ThreadKind,
    ThreadStatus,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.persistence.models.identity import User
from app.persistence.models.policy import PolicyRule
from app.persistence.models.social import Friendship, Invite

NOW = datetime.now(UTC)


async def create_user(
    database: Database,
    *,
    display_name: str = "Dana Whitfield",
    email: str | None = None,
    status: UserStatus = UserStatus.ACTIVE,
    photo_url: str | None = None,
) -> User:
    user_id = str(uuid4())
    user = User(
        id=user_id,
        display_name=display_name,
        email=email or f"{user_id}@example.test",
        locale=UserLocale.EN_US,
        role=UserRole.USER,
        age_attested_at=NOW,
        status=status,
        created_at=NOW,
        photo_url=photo_url,
    )
    async with database.session() as session:
        session.add(user)
        await session.commit()
    return user


async def create_friendship(
    database: Database,
    *,
    requester_id: str,
    addressee_id: str,
    status: FriendshipStatus = FriendshipStatus.PENDING,
    shadow_consent: ShadowConsent = ShadowConsent.NONE,
) -> Friendship:
    friendship = Friendship(
        id=str(uuid4()),
        requester_id=requester_id,
        addressee_id=addressee_id,
        status=status,
        shadow_consent=shadow_consent,
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(friendship)
        await session.commit()
    return friendship


async def create_thread(
    database: Database,
    *,
    requester_id: str,
    addressee_id: str,
    status: ThreadStatus = ThreadStatus.ACTIVE,
) -> Thread:
    """Seed the shadow thread a pair shares, for the consent-withdrawal rule."""
    thread = Thread(
        id=str(uuid4()),
        kind=ThreadKind.SHADOW_SHADOW,
        status=status,
        disclosure_state=DisclosureState.LABELED,
        created_at=NOW,
        last_message_at=NOW,
    )
    async with database.session() as session:
        session.add(thread)
        session.add_all(
            [
                ThreadParticipant(
                    id=str(uuid4()),
                    thread_id=thread.id,
                    user_id=requester_id,
                    role=ParticipantRole.OWNER,
                    joined_at=NOW,
                ),
                ThreadParticipant(
                    id=str(uuid4()),
                    thread_id=thread.id,
                    user_id=addressee_id,
                    role=ParticipantRole.RECIPIENT,
                    joined_at=NOW,
                ),
            ]
        )
        await session.commit()
    return thread


async def create_invite(
    database: Database,
    *,
    owner_id: str,
    token_hash: str,
    status: InviteStatus = InviteStatus.PENDING,
    expires_at: datetime | None = None,
) -> Invite:
    invite = Invite(
        id=str(uuid4()),
        owner_id=owner_id,
        token_hash=token_hash,
        status=status,
        created_at=NOW,
        expires_at=expires_at or NOW + timedelta(days=7),
    )
    async with database.session() as session:
        session.add(invite)
        await session.commit()
    return invite


async def create_group_rule(
    database: Database, *, user_id: str, group_id: str
) -> PolicyRule:
    rule = PolicyRule(
        id=str(uuid4()),
        user_id=user_id,
        scope_type=PolicyScopeType.GROUP,
        scope_id=group_id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.ALLOW,
        created_at=NOW,
        updated_at=NOW,
    )
    async with database.session() as session:
        session.add(rule)
        await session.commit()
    return rule
