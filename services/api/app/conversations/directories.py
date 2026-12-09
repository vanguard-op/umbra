"""Projections a conversation view needs, read from the modules that own them.

Conversations own threads, participants, and messages. An account summary comes
from the identity service, the running shadow from the shadows service, and the
friendship, group, and block facts that gate contact from the friend graph
(C-001, C-005; services/api/AGENTS.md). The adapters below are the only place a
conversation rule crosses a module boundary; they project each service's public
read into the shape this module consumes and never touch another module's store.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Protocol

from app.conversations.schemas import ShadowModel, UserSummary
from app.errors import ProblemException
from app.friends.schemas import FriendshipModel
from app.persistence.models.enums import FriendshipStatus, ShadowConsent

if TYPE_CHECKING:
    from app.friends.service import FriendGraphService
    from app.identity.service import IdentityService
    from app.shadows.service import ShadowService

# The owning services page their reads; a pair lookup walks the pages it needs.
_PAGE_SIZE = 100


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class CounterpartDirectory(Protocol):
    """The account projection the identity module publishes for a user."""

    async def get(self, user_id: str) -> UserSummary | None: ...

    async def get_many(self, user_ids: set[str]) -> dict[str, UserSummary]: ...


class IdentityCounterparts:
    """Project accounts the identity service exposes into counterpart summaries."""

    def __init__(self, identity: IdentityService) -> None:
        self._identity = identity

    async def get(self, user_id: str) -> UserSummary | None:
        """Return the summary, or ``None`` when the account is closed."""
        try:
            user = await self._identity.get_me(user_id=user_id)
        except ProblemException as exc:
            if exc.status not in (401, 403):
                raise
            # Identity reports a missing, suspended, or deleted account as
            # unavailable; a conversation treats that as a closed contact.
            return None
        return UserSummary(
            id=user.id,
            displayName=user.display_name,
            photoUrl=user.photo_url,
        )

    async def get_many(self, user_ids: set[str]) -> dict[str, UserSummary]:
        """Return every summary the identity service still exposes."""
        summaries: dict[str, UserSummary] = {}
        for user_id in user_ids:
            summary = await self.get(user_id)
            if summary is not None:
                summaries[summary.id] = summary
        return summaries


class ShadowDirectory(Protocol):
    """The running shadow projection the shadows module publishes for an owner."""

    async def get(self, user_id: str) -> ShadowModel | None: ...

    async def get_many(self, user_ids: set[str]) -> dict[str, ShadowModel]: ...


class ServiceShadows:
    """Project the shadows service read into the card a conversation shows."""

    def __init__(self, shadows: ShadowService) -> None:
        self._shadows = shadows

    async def get(self, user_id: str) -> ShadowModel | None:
        try:
            shadow = await self._shadows.get_for_owner(user_id)
        except ProblemException as exc:
            if exc.status != 404:
                raise
            return None
        return ShadowModel(
            id=shadow.id,
            userId=shadow.user_id,
            name=shadow.name,
            tone=shadow.tone,
            formality=shadow.formality,
            replyLength=shadow.reply_length,
            emojiUse=shadow.emoji_use,
            status=shadow.status,
            modelVersion=shadow.model_version,
            createdAt=_as_utc(shadow.created_at),
        )

    async def get_many(self, user_ids: set[str]) -> dict[str, ShadowModel]:
        shadows: dict[str, ShadowModel] = {}
        for user_id in user_ids:
            shadow = await self.get(user_id)
            if shadow is not None:
                shadows[shadow.userId] = shadow
        return shadows


@dataclass(frozen=True)
class FriendCandidateFacts:
    """One accepted friendship and the other person it reaches (C-005).

    The conversation projection needs the friendship row and a display name for
    the candidate's recipient; the friends module owns both, so the adapter
    carries them together rather than making the conversation re-read identity.
    """

    friendship: FriendshipModel
    recipient: UserSummary


class FriendDirectory(Protocol):
    """The friend-graph facts a conversation needs, owned by the friends module."""

    async def get_for_participant(
        self, *, friendship_id: str, user_id: str
    ) -> FriendshipModel | None: ...

    async def find_friendship(
        self, first_user_id: str, second_user_id: str
    ) -> FriendshipModel | None: ...

    async def list_accepted_friendships(
        self, *, user_id: str
    ) -> list[FriendCandidateFacts]: ...

    async def list_group_ids(
        self, *, owner_id: str, other_user_id: str
    ) -> list[str]: ...

    async def blocks_between(self, first_user_id: str, second_user_id: str) -> bool: ...


class ServiceFriends:
    """Read friendship, group, and block facts through the friend graph service."""

    def __init__(self, friends: FriendGraphService) -> None:
        self._friends = friends

    async def get_for_participant(
        self, *, friendship_id: str, user_id: str
    ) -> FriendshipModel | None:
        """Return the caller's friendship by identifier, newest first."""
        cursor: str | None = None
        while True:
            page = await self._friends.list_friendships(
                user_id=user_id, status=None, cursor=cursor, limit=_PAGE_SIZE
            )
            for item in page.items:
                if item.friendship.id == friendship_id:
                    return item.friendship
            cursor = page.nextCursor
            if cursor is None:
                return None

    async def find_friendship(
        self, first_user_id: str, second_user_id: str
    ) -> FriendshipModel | None:
        """Return the newest friendship the pair shares, in either direction."""
        pair = {first_user_id, second_user_id}
        cursor: str | None = None
        while True:
            page = await self._friends.list_friendships(
                user_id=first_user_id, status=None, cursor=cursor, limit=_PAGE_SIZE
            )
            for item in page.items:
                friendship = item.friendship
                if {friendship.requesterId, friendship.addresseeId} == pair:
                    return friendship
            cursor = page.nextCursor
            if cursor is None:
                return None

    async def list_accepted_friendships(
        self, *, user_id: str
    ) -> list[FriendCandidateFacts]:
        """Return every accepted-or-blocked friendship the user participates in.

        C-005 revision 5 carries these as the owner's friend candidates. A block
        moves the pair's friendship to ``blocked`` and supersedes consent, so
        both states are candidates; the runtime renders the blocked state and
        proposes no contact. A closed account is dropped because there is no
        name to show and no contact to propose. Order is newest first.
        """
        candidates: list[FriendCandidateFacts] = []
        cursor: str | None = None
        while True:
            page = await self._friends.list_friendships(
                user_id=user_id,
                status=None,
                cursor=cursor,
                limit=_PAGE_SIZE,
            )
            candidates.extend(
                FriendCandidateFacts(
                    friendship=item.friendship,
                    recipient=item.counterpart,
                )
                for item in page.items
                if item.friendship.status
                in (FriendshipStatus.ACCEPTED, FriendshipStatus.BLOCKED)
            )
            cursor = page.nextCursor
            if cursor is None:
                return candidates

    async def list_group_ids(
        self, *, owner_id: str, other_user_id: str
    ) -> list[str]:
        """Return the owner's groups that contain the other participant."""
        groups = []
        cursor: str | None = None
        while True:
            page = await self._friends.list_groups(
                owner_id=owner_id, cursor=cursor, limit=_PAGE_SIZE
            )
            groups.extend(page.items)
            cursor = page.nextCursor
            if cursor is None:
                break
        # The friend service lists newest first; keep the thread-context order
        # stable by creation time, the order the previous projection had.
        groups.sort(key=lambda group: (group.createdAt, group.id))
        group_ids: list[str] = []
        for group in groups:
            member_cursor: str | None = None
            while True:
                members = await self._friends.list_group_members(
                    owner_id=owner_id,
                    group_id=group.id,
                    cursor=member_cursor,
                    limit=_PAGE_SIZE,
                )
                if any(member.userId == other_user_id for member in members.items):
                    group_ids.append(group.id)
                    break
                member_cursor = members.nextCursor
                if member_cursor is None:
                    break
        return group_ids

    async def blocks_between(self, first_user_id: str, second_user_id: str) -> bool:
        """Return whether either account has blocked the other."""
        for owner_id, blocked_id in (
            (first_user_id, second_user_id),
            (second_user_id, first_user_id),
        ):
            cursor: str | None = None
            while True:
                page = await self._friends.list_blocks(
                    user_id=owner_id, cursor=cursor, limit=_PAGE_SIZE
                )
                if any(block.blockedUserId == blocked_id for block in page.items):
                    return True
                cursor = page.nextCursor
                if cursor is None:
                    break
        return False


def permits_contact(friendship: FriendshipModel | None) -> bool:
    """Return whether a friendship still permits shadow contact (C-001)."""
    return (
        friendship is not None
        and friendship.status == FriendshipStatus.ACCEPTED
        and friendship.shadowConsent != ShadowConsent.NONE
    )
