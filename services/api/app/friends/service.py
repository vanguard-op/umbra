"""Friend graph domain rules (C-001; FEAT-003, FEAT-010).

The service owns the transaction boundary. A friendship is a consent record: the
addressee's scope governs whether either shadow may open a thread, a block
supersedes that consent, and an invitation resolves at most once into a pending
friendship. Analytics events fire only after the unit of work commits.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.actions.service import lapse_pending_approvals_for_threads
from app.conversations.service import close_shadow_threads_for_pair
from app.errors import ProblemException
from app.friends import repository
from app.friends.counterparts import CounterpartDirectory
from app.friends.events import FriendAnalytics
from app.friends.invite_delivery import InviteDelivery
from app.friends.pagination import decode_cursor, encode_cursor
from app.friends.policy_scope import remove_group_rules
from app.friends.schemas import (
    AddFriendGroupMemberRequest,
    BlockModel,
    BlockPage,
    CreateBlockRequest,
    CreateFriendGroupRequest,
    CreateFriendshipRequest,
    CreateInviteRequest,
    DecideFriendshipRequest,
    DeclineInviteResponse,
    FriendGroupMemberModel,
    FriendGroupMemberPage,
    FriendGroupModel,
    FriendGroupPage,
    FriendshipListItem,
    FriendshipModel,
    FriendshipPage,
    FriendshipVoiceModel,
    InviteContext,
    InviteLink,
    InvitePage,
    InviteSummary,
    InviteView,
    PutFriendshipVoiceRequest,
    ResolveInviteRequest,
    UpdateFriendGroupRequest,
    UpdateFriendshipRequest,
)
from app.persistence.database import Database
from app.persistence.models.enums import FriendshipStatus, InviteStatus, ShadowConsent
from app.persistence.models.social import (
    Block,
    FriendGroup,
    FriendGroupMember,
    Friendship,
    FriendshipVoice,
    Invite,
)
from app.policy.telemetry import emit_policy_rule_changed

_INVITE_LIFETIME = timedelta(days=7)
_TOKEN_BYTES = 32


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _friendship_model(friendship: Friendship) -> FriendshipModel:
    return FriendshipModel(
        id=friendship.id,
        requesterId=friendship.requester_id,
        addresseeId=friendship.addressee_id,
        status=friendship.status,
        shadowConsent=friendship.shadow_consent,
        createdAt=_as_utc(friendship.created_at),
        respondedAt=None
        if friendship.responded_at is None
        else _as_utc(friendship.responded_at),
    )


def _invite_view(invite: Invite) -> InviteView:
    return InviteView(
        id=invite.id,
        ownerId=invite.owner_id,
        invitedEmail=invite.invited_email,
        status=invite.status,
        friendshipId=invite.friendship_id,
        createdAt=_as_utc(invite.created_at),
        expiresAt=_as_utc(invite.expires_at),
        resolvedAt=None if invite.resolved_at is None else _as_utc(invite.resolved_at),
    )


def _group_model(group: FriendGroup) -> FriendGroupModel:
    return FriendGroupModel(
        id=group.id,
        ownerId=group.owner_id,
        name=group.name,
        createdAt=_as_utc(group.created_at),
    )


def _group_member_model(member: FriendGroupMember) -> FriendGroupMemberModel:
    return FriendGroupMemberModel(
        id=member.id,
        groupId=member.group_id,
        userId=member.user_id,
        addedAt=_as_utc(member.added_at),
    )


def _block_model(block: Block) -> BlockModel:
    return BlockModel(
        id=block.id,
        userId=block.user_id,
        blockedUserId=block.blocked_user_id,
        createdAt=_as_utc(block.created_at),
    )


def _friendship_voice_model(voice: FriendshipVoice) -> FriendshipVoiceModel:
    return FriendshipVoiceModel(
        id=voice.id,
        userId=voice.user_id,
        friendshipId=voice.friendship_id,
        tone=voice.tone,
        formality=voice.formality,
        replyLength=voice.reply_length,
        emojiUse=voice.emoji_use,
        createdAt=_as_utc(voice.created_at),
        updatedAt=_as_utc(voice.updated_at),
    )


def _other_party(friendship: Friendship, user_id: str) -> str:
    return (
        friendship.addressee_id
        if friendship.requester_id == user_id
        else friendship.requester_id
    )


def _not_found(detail: str = "The requested resource was not found.") -> ProblemException:
    return ProblemException(status=404, detail=detail)


def _cursor_or_bad_request(cursor: str | None) -> None:
    # Decoding happens in the repository; an invalid cursor is a client error.
    if cursor is not None:
        try:
            decode_cursor(cursor)
        except ValueError as exc:
            raise ProblemException(status=400, detail="The cursor is not valid.") from exc


async def _ensure_group_name_available(
    session: AsyncSession,
    *,
    owner_id: str,
    name: str,
    exclude_group_id: str | None = None,
) -> None:
    """Reject a name another of the owner's groups already holds (FEAT-005)."""
    duplicate = await repository.find_group_by_name(
        session,
        owner_id=owner_id,
        name=name,
        exclude_group_id=exclude_group_id,
    )
    if duplicate is not None:
        raise ProblemException(
            status=409,
            detail="Another group already uses this name.",
        )


async def _voice_friendship(
    session: AsyncSession, *, friendship_id: str, user_id: str
) -> Friendship:
    """Load the friendship a voice request targets and apply its access rules.

    C-001 revision 16 distinguishes a stranger from a closed friendship: a caller
    who is not a participant gets 403, while a blocked or revoked friendship is a
    409 state conflict. An absent friendship stays a 404.
    """
    friendship = await repository.get_friendship_for_participant(
        session, friendship_id=friendship_id, user_id=user_id
    )
    if friendship is None:
        # The owner-scoped read above is the authorization boundary. A second
        # identifier-only read only separates a stranger (403) from an absent
        # friendship (404), as C-001 revision 16 requires.
        if not await repository.friendship_exists(
            session, friendship_id=friendship_id
        ):
            raise _not_found()
        raise ProblemException(
            status=403,
            detail="Only a participant can manage the voice for this friendship.",
        )
    if friendship.status in (FriendshipStatus.BLOCKED, FriendshipStatus.REVOKED):
        raise ProblemException(
            status=409,
            detail="The voice cannot change while this friendship is blocked or revoked.",
        )
    return friendship


class FriendGraphService:
    """Domain rules for friendships, invites, groups, and blocks."""

    def __init__(
        self,
        database: Database,
        counterparts: CounterpartDirectory,
        invites: InviteDelivery,
        analytics: FriendAnalytics | None = None,
    ) -> None:
        self._database = database
        self._counterparts = counterparts
        self._invites = invites
        self._analytics = analytics or FriendAnalytics()

    async def list_friendships(
        self,
        *,
        user_id: str,
        status: FriendshipStatus | None,
        cursor: str | None,
        limit: int,
    ) -> FriendshipPage:
        _cursor_or_bad_request(cursor)
        async with self._database.unit_of_work() as uow:
            rows = await repository.list_friendships(
                uow.session,
                user_id=user_id,
                status=status,
                cursor=cursor,
                limit=limit,
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            users = await self._counterparts.get_many(
                {_other_party(row, user_id) for row in page_rows}
            )
            items: list[FriendshipListItem] = []
            for friendship in page_rows:
                counterpart = users.get(_other_party(friendship, user_id))
                if counterpart is None:
                    # A closed account closes the contact for the other side.
                    continue
                items.append(
                    FriendshipListItem(
                        friendship=_friendship_model(friendship),
                        counterpart=counterpart,
                    )
                )
            next_cursor = None
            if has_more and page_rows:
                last = page_rows[-1]
                next_cursor = encode_cursor(last.created_at, last.id)
        return FriendshipPage(items=items, nextCursor=next_cursor)

    async def create_friendship(
        self, *, requester_id: str, payload: CreateFriendshipRequest
    ) -> FriendshipModel:
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            addressee = await self._counterparts.get(payload.addresseeId)
            if addressee is None:
                raise _not_found("The account was not found.")
            if addressee.id == requester_id:
                raise ProblemException(
                    status=422, detail="A friendship request needs another account."
                )
            if await repository.get_block_between(
                uow.session, user_id=requester_id, blocked_user_id=addressee.id
            ) or await repository.get_block_between(
                uow.session, user_id=addressee.id, blocked_user_id=requester_id
            ):
                # Block supersedes consent and the blocker is never notified.
                raise ProblemException(
                    status=403, detail="Friend requests are not available for this account."
                )

            existing = await repository.find_friendship_between(
                uow.session, requester_id, addressee.id
            )
            if existing is not None:
                if existing.status == FriendshipStatus.PENDING:
                    if existing.requester_id == requester_id:
                        raise ProblemException(
                            status=409,
                            detail="A pending friend request already exists between the accounts.",
                        )
                    # Both people sent a request; the two merge into one pending entry.
                    return _friendship_model(existing)
                if existing.status != FriendshipStatus.REVOKED:
                    raise ProblemException(
                        status=409,
                        detail="A friendship already exists between the accounts.",
                    )
                # A revoked friendship can reconnect with a fresh request and a
                # newly chosen consent scope; the earlier threads stay closed
                # (FEAT-003, Flow 9 alternate path E). A row already in this
                # direction is reactivated because the pair holds one per
                # direction (schema.md Friendship).
                own_direction = await repository.find_friendship_direction(
                    uow.session, requester_id, addressee.id
                )
                if own_direction is not None:
                    if own_direction.status != FriendshipStatus.REVOKED:
                        raise ProblemException(
                            status=409,
                            detail="A friendship already exists between the accounts.",
                        )
                    own_direction.status = FriendshipStatus.PENDING
                    own_direction.shadow_consent = ShadowConsent.NONE
                    own_direction.responded_at = None
                    own_direction.created_at = now
                    return _friendship_model(own_direction)
            friendship = await repository.add_friendship(
                uow.session,
                requester_id=requester_id,
                addressee_id=addressee.id,
                status=FriendshipStatus.PENDING,
                shadow_consent=ShadowConsent.NONE,
                created_at=now,
            )
            result = _friendship_model(friendship)
        return result

    async def decide_friendship(
        self,
        *,
        user_id: str,
        friendship_id: str,
        payload: DecideFriendshipRequest,
    ) -> FriendshipModel:
        now = datetime.now(UTC)
        accepted = payload.status == "accepted"
        async with self._database.unit_of_work() as uow:
            friendship = await repository.get_friendship_for_participant(
                uow.session, friendship_id=friendship_id, user_id=user_id
            )
            if friendship is None:
                raise _not_found()
            if user_id != friendship.addressee_id:
                raise ProblemException(
                    status=403, detail="Only the addressee can decide this request."
                )
            if friendship.status != FriendshipStatus.PENDING:
                raise ProblemException(status=409, detail="The request was already decided.")
            requester = await self._counterparts.get(friendship.requester_id)
            if requester is None:
                raise _not_found()
            if await repository.get_block_between(
                uow.session,
                user_id=friendship.requester_id,
                blocked_user_id=friendship.addressee_id,
            ) or await repository.get_block_between(
                uow.session,
                user_id=friendship.addressee_id,
                blocked_user_id=friendship.requester_id,
            ):
                raise ProblemException(
                    status=403, detail="This request is not available."
                )

            if accepted:
                if payload.shadowConsent is None:  # guarded by the request model
                    raise ProblemException(status=422, detail="Consent is required.")
                friendship.status = FriendshipStatus.ACCEPTED
                friendship.shadow_consent = payload.shadowConsent
            else:
                # A decline records no reason; the requester only sees it close.
                friendship.status = FriendshipStatus.DECLINED
                friendship.shadow_consent = ShadowConsent.NONE
            friendship.responded_at = now
            result = _friendship_model(friendship)
        if accepted and payload.shadowConsent is not None:
            consent = payload.shadowConsent.value
            self._analytics.friend_request_accepted(
                user_id=user_id, shadow_consent=consent
            )
            if payload.shadowConsent != ShadowConsent.NONE:
                self._analytics.shadow_consent_granted(
                    user_id=user_id, shadow_consent=consent
                )
        return result

    async def update_friendship(
        self,
        *,
        user_id: str,
        friendship_id: str,
        payload: UpdateFriendshipRequest,
    ) -> FriendshipModel:
        async with self._database.unit_of_work() as uow:
            friendship = await repository.get_friendship_for_participant(
                uow.session, friendship_id=friendship_id, user_id=user_id
            )
            if friendship is None:
                raise _not_found()
            other_id = _other_party(friendship, user_id)
            if await self._counterparts.get(other_id) is None:
                raise _not_found()
            if await repository.get_block_between(
                uow.session, user_id=user_id, blocked_user_id=other_id
            ) or await repository.get_block_between(
                uow.session, user_id=other_id, blocked_user_id=user_id
            ):
                raise ProblemException(status=403, detail="This friendship is not available.")
            if friendship.status != FriendshipStatus.ACCEPTED:
                raise ProblemException(
                    status=409, detail="Consent can change on an accepted friendship only."
                )
            changed = friendship.shadow_consent != payload.shadowConsent
            friendship.shadow_consent = payload.shadowConsent
            withdrawn = changed and payload.shadowConsent == ShadowConsent.NONE
            if payload.shadowConsent == ShadowConsent.NONE:
                # FEAT-010: withdrawal stops agent contact at once. The current
                # thread closes inside this unit of work so the consent change and
                # the read-only thread commit together (C-001).
                await close_shadow_threads_for_pair(
                    uow.session,
                    first_user_id=friendship.requester_id,
                    second_user_id=friendship.addressee_id,
                )
            result = _friendship_model(friendship)
        if changed and payload.shadowConsent != ShadowConsent.NONE:
            self._analytics.shadow_consent_granted(
                user_id=user_id, shadow_consent=payload.shadowConsent.value
            )
        elif withdrawn:
            self._analytics.consent_withdrawn(
                user_id=user_id, shadow_consent=payload.shadowConsent.value
            )
        return result

    async def get_friendship_voice(
        self, *, user_id: str, friendship_id: str
    ) -> FriendshipVoiceModel:
        """Return the caller's own override, or 404 when this friend inherits."""
        async with self._database.unit_of_work() as uow:
            await _voice_friendship(
                uow.session, friendship_id=friendship_id, user_id=user_id
            )
            voice = await repository.get_friendship_voice(
                uow.session, user_id=user_id, friendship_id=friendship_id
            )
            if voice is None:
                raise _not_found("No voice override is set for this friendship.")
            result = _friendship_voice_model(voice)
        return result

    async def put_friendship_voice(
        self,
        *,
        user_id: str,
        friendship_id: str,
        payload: PutFriendshipVoiceRequest,
    ) -> FriendshipVoiceModel:
        """Create or replace the caller's voice override for one friend."""
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            await _voice_friendship(
                uow.session, friendship_id=friendship_id, user_id=user_id
            )
            voice = await repository.get_friendship_voice(
                uow.session, user_id=user_id, friendship_id=friendship_id
            )
            if voice is None:
                voice = await repository.add_friendship_voice(
                    uow.session,
                    user_id=user_id,
                    friendship_id=friendship_id,
                    tone=payload.tone,
                    formality=payload.formality,
                    reply_length=payload.replyLength,
                    emoji_use=payload.emojiUse,
                    created_at=now,
                )
            else:
                voice.tone = payload.tone
                voice.formality = payload.formality
                voice.reply_length = payload.replyLength
                voice.emoji_use = payload.emojiUse
                voice.updated_at = now
                await uow.session.flush()
            result = _friendship_voice_model(voice)
        self._analytics.voice_updated(user_id=user_id, tone=result.tone.value)
        return result

    async def delete_friendship_voice(
        self, *, user_id: str, friendship_id: str
    ) -> None:
        """Remove the caller's override so later replies use the shadow voice."""
        async with self._database.unit_of_work() as uow:
            await _voice_friendship(
                uow.session, friendship_id=friendship_id, user_id=user_id
            )
            voice = await repository.get_friendship_voice(
                uow.session, user_id=user_id, friendship_id=friendship_id
            )
            if voice is not None:
                await repository.delete_friendship_voice(uow.session, voice)

    async def revoke_friendship(self, *, user_id: str, friendship_id: str) -> None:
        async with self._database.unit_of_work() as uow:
            friendship = await repository.get_friendship_for_participant(
                uow.session, friendship_id=friendship_id, user_id=user_id
            )
            if friendship is None:
                raise _not_found()
            if friendship.status not in (
                FriendshipStatus.PENDING,
                FriendshipStatus.ACCEPTED,
            ):
                raise ProblemException(
                    status=409, detail="This friendship is already closed."
                )
            now = datetime.now(UTC)
            friendship.status = FriendshipStatus.REVOKED
            friendship.responded_at = now
            # Removing a friend closes every open thread read-only and lapses
            # any unanswered approval without running its action, in the same
            # unit of work as the revocation (FEAT-003; schema.md Friendship).
            closed_thread_ids = await close_shadow_threads_for_pair(
                uow.session,
                first_user_id=friendship.requester_id,
                second_user_id=friendship.addressee_id,
            )
            await lapse_pending_approvals_for_threads(
                uow.session, thread_ids=closed_thread_ids
            )
        # EVT-037 fires once, after the revocation commits. No notice is sent to
        # the other owner; the change is visible when they next read the friend
        # list or the closed thread (FEAT-003, Flow 9).
        self._analytics.friendship_revoked(user_id=user_id)

    async def list_invites(
        self,
        *,
        owner_id: str,
        status: InviteStatus | None,
        cursor: str | None,
        limit: int,
    ) -> InvitePage:
        _cursor_or_bad_request(cursor)
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            await repository.expire_invites(uow.session, now=now, owner_id=owner_id)
            rows = await repository.list_invites(
                uow.session,
                owner_id=owner_id,
                status=status,
                cursor=cursor,
                limit=limit,
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            items = [_invite_view(row) for row in page_rows]
            next_cursor = None
            if has_more and page_rows:
                next_cursor = encode_cursor(page_rows[-1].created_at, page_rows[-1].id)
        return InvitePage(items=items, nextCursor=next_cursor)

    async def create_invite(self, *, owner_id: str, payload: CreateInviteRequest) -> InviteLink:
        token = secrets.token_urlsafe(_TOKEN_BYTES)
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            owner = await self._counterparts.get(owner_id)
            if owner is None:
                raise _not_found("The account was not found.")
            invite = await repository.add_invite(
                uow.session,
                owner_id=owner_id,
                token_hash=token_hash,
                invited_email=payload.invitedEmail,
                created_at=now,
                expires_at=now + _INVITE_LIFETIME,
            )
            result = InviteLink(invite=_invite_view(invite), token=token)
        self._analytics.invite_sent(user_id=owner_id, status=InviteStatus.PENDING.value)
        if payload.invitedEmail is not None:
            # The invite is already committed; delivery runs outside the transaction
            # so a provider failure records a receipt without undoing the invite.
            await self._invites.send(
                inviter_id=owner_id,
                inviter_display_name=owner.displayName,
                invitee_email=payload.invitedEmail,
                invite_token=token,
            )
        return result

    async def get_invite_context(self, *, token: str) -> InviteContext:
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            invite = await repository.get_invite_by_hash(uow.session, token_hash)
            if invite is None:
                raise _not_found("The invitation is not available.")
            if invite.status == InviteStatus.PENDING and _as_utc(invite.expires_at) <= now:
                invite.status = InviteStatus.EXPIRED
                await uow.commit()
                raise _not_found("The invitation is not available.")
            if invite.status != InviteStatus.PENDING:
                raise _not_found("The invitation is not available.")
            inviter = await self._counterparts.get(invite.owner_id)
            if inviter is None:
                raise _not_found("The invitation is not available.")
            result = InviteContext(
                invite=InviteSummary(
                    id=invite.id,
                    status=invite.status,
                    expiresAt=_as_utc(invite.expires_at),
                ),
                inviter=inviter,
            )
        return result

    async def resolve_invite(
        self, *, recipient_id: str, token: str, payload: ResolveInviteRequest
    ) -> FriendshipModel:
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            invite = await repository.get_invite_by_hash(
                uow.session, token_hash, for_update=True
            )
            if invite is None:
                raise _not_found("The invitation is not available.")
            if invite.status == InviteStatus.PENDING and _as_utc(invite.expires_at) <= now:
                invite.status = InviteStatus.EXPIRED
                await uow.commit()
                raise ProblemException(
                    status=409,
                    detail="The invitation has expired. Ask the owner for a new one.",
                )
            if invite.status != InviteStatus.PENDING:
                raise ProblemException(
                    status=409,
                    detail="The invitation was already used or withdrawn.",
                )
            if invite.owner_id == recipient_id:
                raise ProblemException(
                    status=403, detail="The owner cannot resolve their own invitation."
                )
            owner = await self._counterparts.get(invite.owner_id)
            if owner is None:
                raise ProblemException(
                    status=409, detail="The invitation is no longer available."
                )
            if await repository.get_block_between(
                uow.session, user_id=owner.id, blocked_user_id=recipient_id
            ) or await repository.get_block_between(
                uow.session, user_id=recipient_id, blocked_user_id=owner.id
            ):
                raise ProblemException(
                    status=403, detail="The invitation is not available for this account."
                )

            friendship = await repository.find_friendship_between(
                uow.session, owner.id, recipient_id
            )
            if friendship is not None and friendship.status == FriendshipStatus.PENDING:
                friendship.shadow_consent = payload.shadowConsent
            elif friendship is not None and friendship.status == FriendshipStatus.REVOKED:
                # A new invite after a revocation reconnects the pair with the
                # consent chosen here, leaving the earlier threads closed
                # (FEAT-003, Flow 9 alternate path E). The pair holds one row per
                # direction, so a row in the inviter's direction is reactivated.
                inviting_direction = await repository.find_friendship_direction(
                    uow.session, owner.id, recipient_id
                )
                if inviting_direction is not None:
                    if inviting_direction.status != FriendshipStatus.REVOKED:
                        raise ProblemException(
                            status=409,
                            detail="A friendship already exists between the accounts.",
                        )
                    inviting_direction.status = FriendshipStatus.PENDING
                    inviting_direction.shadow_consent = payload.shadowConsent
                    inviting_direction.responded_at = None
                    inviting_direction.created_at = now
                    friendship = inviting_direction
                else:
                    friendship = await repository.add_friendship(
                        uow.session,
                        requester_id=owner.id,
                        addressee_id=recipient_id,
                        status=FriendshipStatus.PENDING,
                        shadow_consent=payload.shadowConsent,
                        created_at=now,
                    )
            elif friendship is not None:
                raise ProblemException(
                    status=409,
                    detail="A friendship already exists between the accounts.",
                )
            else:
                friendship = await repository.add_friendship(
                    uow.session,
                    requester_id=owner.id,
                    addressee_id=recipient_id,
                    status=FriendshipStatus.PENDING,
                    shadow_consent=payload.shadowConsent,
                    created_at=now,
                )
            invite.status = InviteStatus.RESOLVED
            invite.friendship_id = friendship.id
            invite.resolved_at = now
            result = _friendship_model(friendship)
        consent = payload.shadowConsent.value
        self._analytics.friend_request_received(
            user_id=recipient_id, status=FriendshipStatus.PENDING.value
        )
        if payload.shadowConsent != ShadowConsent.NONE:
            self._analytics.shadow_consent_granted(
                user_id=recipient_id, shadow_consent=consent
            )
        return result

    async def decline_invite(
        self, *, recipient_id: str, token: str
    ) -> DeclineInviteResponse:
        """Decline an invitation, closing the invite and the friendship in one transaction.

        C-001 revision 7 replaces resolve-with-none followed by a declined decision: the
        invite is consumed and the friendship ends declined with the none consent scope in
        the same unit of work, with no reason recorded (FEAT-003, Flow 2 alternate path A).
        """
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            invite = await repository.get_invite_by_hash(
                uow.session, token_hash, for_update=True
            )
            if invite is None:
                raise _not_found("The invitation is not available.")
            if invite.status == InviteStatus.PENDING and _as_utc(invite.expires_at) <= now:
                invite.status = InviteStatus.EXPIRED
                await uow.commit()
                raise ProblemException(
                    status=409,
                    detail="The invitation has expired. Ask the owner for a new one.",
                )
            if invite.status != InviteStatus.PENDING:
                raise ProblemException(
                    status=409,
                    detail="The invitation was already used or withdrawn.",
                )
            if invite.owner_id == recipient_id:
                raise ProblemException(
                    status=403, detail="The owner cannot decline their own invitation."
                )
            owner = await self._counterparts.get(invite.owner_id)
            if owner is None:
                raise ProblemException(
                    status=409, detail="The invitation is no longer available."
                )
            if await repository.get_block_between(
                uow.session, user_id=owner.id, blocked_user_id=recipient_id
            ) or await repository.get_block_between(
                uow.session, user_id=recipient_id, blocked_user_id=owner.id
            ):
                raise ProblemException(
                    status=403, detail="The invitation is not available for this account."
                )

            friendship = await repository.find_friendship_between(
                uow.session, owner.id, recipient_id
            )
            if friendship is not None and friendship.status == FriendshipStatus.REVOKED:
                # A new invite after a revocation is a fresh connection; a
                # decline closes it with no reason (FEAT-003, Flow 9).
                inviting_direction = await repository.find_friendship_direction(
                    uow.session, owner.id, recipient_id
                )
                if inviting_direction is not None:
                    if inviting_direction.status != FriendshipStatus.REVOKED:
                        raise ProblemException(
                            status=409,
                            detail="A friendship already exists between the accounts.",
                        )
                    friendship = inviting_direction
                    friendship.created_at = now
                else:
                    friendship = None
            elif friendship is not None and friendship.status != FriendshipStatus.PENDING:
                raise ProblemException(
                    status=409,
                    detail="A friendship already exists between the accounts.",
                )
            if friendship is None:
                friendship = await repository.add_friendship(
                    uow.session,
                    requester_id=owner.id,
                    addressee_id=recipient_id,
                    status=FriendshipStatus.DECLINED,
                    shadow_consent=ShadowConsent.NONE,
                    created_at=now,
                )
            friendship.status = FriendshipStatus.DECLINED
            friendship.shadow_consent = ShadowConsent.NONE
            friendship.responded_at = now
            invite.status = InviteStatus.RESOLVED
            invite.friendship_id = friendship.id
            invite.resolved_at = now
            result = DeclineInviteResponse(
                invite=InviteSummary(
                    id=invite.id,
                    status=invite.status,
                    expiresAt=_as_utc(invite.expires_at),
                ),
                friendship=_friendship_model(friendship),
            )
        return result

    async def list_groups(
        self, *, owner_id: str, cursor: str | None, limit: int
    ) -> FriendGroupPage:
        _cursor_or_bad_request(cursor)
        async with self._database.unit_of_work() as uow:
            rows = await repository.list_groups(
                uow.session, owner_id=owner_id, cursor=cursor, limit=limit
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            items = [_group_model(row) for row in page_rows]
            next_cursor = None
            if has_more and page_rows:
                next_cursor = encode_cursor(page_rows[-1].created_at, page_rows[-1].id)
        return FriendGroupPage(items=items, nextCursor=next_cursor)

    async def create_group(
        self, *, owner_id: str, payload: CreateFriendGroupRequest
    ) -> FriendGroupModel:
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            await _ensure_group_name_available(
                uow.session, owner_id=owner_id, name=payload.name
            )
            group = await repository.add_group(
                uow.session, owner_id=owner_id, name=payload.name, created_at=now
            )
            result = _group_model(group)
        return result

    async def update_group(
        self, *, owner_id: str, group_id: str, payload: UpdateFriendGroupRequest
    ) -> FriendGroupModel:
        async with self._database.unit_of_work() as uow:
            group = await repository.get_group_for_owner(
                uow.session, group_id=group_id, owner_id=owner_id
            )
            if group is None:
                raise _not_found()
            if payload.name != group.name:
                await _ensure_group_name_available(
                    uow.session,
                    owner_id=owner_id,
                    name=payload.name,
                    exclude_group_id=group.id,
                )
            group.name = payload.name
            result = _group_model(group)
        return result

    async def delete_group(self, *, owner_id: str, group_id: str) -> None:
        async with self._database.unit_of_work() as uow:
            group = await repository.get_group_for_owner(
                uow.session, group_id=group_id, owner_id=owner_id
            )
            if group is None:
                raise _not_found()
            # FEAT-005 and Screen 26: the confirmed delete removes the group's
            # memberships and every group-scoped rule in one unit of work, so a
            # failure leaves nothing deleted and affected actions then fall back to
            # the next matching scope because the rule no longer exists.
            deleted_rules = await remove_group_rules(
                uow.session, owner_id=owner_id, group_id=group_id
            )
            await repository.delete_group(uow.session, group)
        # EVT-027 fires for each removed rule only after the deletion commits.
        for rule in deleted_rules:
            emit_policy_rule_changed(rule)

    async def list_group_members(
        self, *, owner_id: str, group_id: str, cursor: str | None, limit: int
    ) -> FriendGroupMemberPage:
        _cursor_or_bad_request(cursor)
        async with self._database.unit_of_work() as uow:
            group = await repository.get_group_for_owner(
                uow.session, group_id=group_id, owner_id=owner_id
            )
            if group is None:
                raise _not_found()
            rows = await repository.list_group_members(
                uow.session, group_id=group_id, cursor=cursor, limit=limit
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            items = [_group_member_model(row) for row in page_rows]
            next_cursor = None
            if has_more and page_rows:
                next_cursor = encode_cursor(page_rows[-1].added_at, page_rows[-1].id)
        return FriendGroupMemberPage(items=items, nextCursor=next_cursor)

    async def add_group_member(
        self,
        *,
        owner_id: str,
        group_id: str,
        payload: AddFriendGroupMemberRequest,
    ) -> FriendGroupMemberModel:
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            group = await repository.get_group_for_owner(
                uow.session, group_id=group_id, owner_id=owner_id
            )
            if group is None:
                raise _not_found()
            member_user = await self._counterparts.get(payload.userId)
            if member_user is None:
                raise _not_found("The account was not found.")
            if member_user.id == owner_id:
                raise ProblemException(
                    status=422, detail="The owner is not a member of their own group."
                )
            existing = await repository.get_group_member(
                uow.session, group_id=group_id, user_id=member_user.id
            )
            if existing is not None:
                raise ProblemException(
                    status=409, detail="The user is already a member of this group."
                )
            member = await repository.add_group_member(
                uow.session, group_id=group_id, user_id=member_user.id, added_at=now
            )
            result = _group_member_model(member)
        return result

    async def remove_group_member(
        self, *, owner_id: str, group_id: str, user_id: str
    ) -> None:
        async with self._database.unit_of_work() as uow:
            group = await repository.get_group_for_owner(
                uow.session, group_id=group_id, owner_id=owner_id
            )
            if group is None:
                raise _not_found()
            member = await repository.get_group_member(
                uow.session, group_id=group_id, user_id=user_id
            )
            if member is None:
                raise _not_found()
            await repository.delete_group_member(uow.session, member)

    async def list_blocks(
        self, *, user_id: str, cursor: str | None, limit: int
    ) -> BlockPage:
        _cursor_or_bad_request(cursor)
        async with self._database.unit_of_work() as uow:
            rows = await repository.list_blocks(
                uow.session, user_id=user_id, cursor=cursor, limit=limit
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            items = [_block_model(row) for row in page_rows]
            next_cursor = None
            if has_more and page_rows:
                next_cursor = encode_cursor(page_rows[-1].created_at, page_rows[-1].id)
        return BlockPage(items=items, nextCursor=next_cursor)

    async def create_block(
        self, *, user_id: str, payload: CreateBlockRequest
    ) -> BlockModel:
        now = datetime.now(UTC)
        async with self._database.unit_of_work() as uow:
            blocked = await self._counterparts.get(payload.blockedUserId)
            if blocked is None:
                raise _not_found("The account was not found.")
            if blocked.id == user_id:
                raise ProblemException(status=422, detail="An account cannot block itself.")
            existing = await repository.get_block_between(
                uow.session, user_id=user_id, blocked_user_id=blocked.id
            )
            if existing is not None:
                raise ProblemException(
                    status=409, detail="This person is already blocked."
                )
            block = await repository.add_block(
                uow.session,
                user_id=user_id,
                blocked_user_id=blocked.id,
                created_at=now,
            )
            # A block supersedes consent: the pair's friendship reads blocked, the
            # shared open thread turns read-only, and the block, the friendship, and
            # the thread commit as one unit (FEAT-010; schema.md Block, Friendship).
            await repository.set_friendship_state_for_pair(
                uow.session,
                first_user_id=user_id,
                second_user_id=blocked.id,
                status=FriendshipStatus.BLOCKED,
                shadow_consent=ShadowConsent.NONE,
            )
            await close_shadow_threads_for_pair(
                uow.session, first_user_id=user_id, second_user_id=blocked.id
            )
            result = _block_model(block)
        return result

    async def delete_block(self, *, user_id: str, block_id: str) -> None:
        async with self._database.unit_of_work() as uow:
            block = await repository.get_block_for_owner(
                uow.session, block_id=block_id, user_id=user_id
            )
            if block is None:
                raise _not_found()
            await repository.delete_block(uow.session, block)
            # Unblocking restores the friendship as accepted with no consent and
            # leaves the thread closed until fresh consent opens a new one
            # (FEAT-010). A block the other person still holds keeps it blocked.
            if (
                await repository.get_block_between(
                    uow.session,
                    user_id=block.blocked_user_id,
                    blocked_user_id=user_id,
                )
                is None
            ):
                await repository.set_friendship_state_for_pair(
                    uow.session,
                    first_user_id=user_id,
                    second_user_id=block.blocked_user_id,
                    status=FriendshipStatus.ACCEPTED,
                    shadow_consent=ShadowConsent.NONE,
                )
