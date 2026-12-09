"""Request and response schemas for the friend graph (C-001; FEAT-003).

Entity projections reuse the property names ``docs/Umbra/schema.md`` declares and
the transport envelopes the frozen contract adds. Optional entity properties are
omitted from a response rather than sent as ``null``; a page's ``nextCursor`` is
the one nullable field the contract requires.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_serializer,
    model_validator,
)

from app.persistence.models.enums import (
    EmojiUse,
    FriendshipStatus,
    InviteStatus,
    ReplyLength,
    ShadowConsent,
    ShadowFormality,
    ShadowTone,
)

_EMAIL_MAX_LENGTH = 320
_GROUP_NAME_MAX_LENGTH = 60


class _ResponseModel(BaseModel):
    """A response projection that drops unset optional entity properties."""

    model_config = ConfigDict(extra="forbid")

    @model_serializer(mode="wrap")
    def _drop_unset(self, handler: object) -> object:
        data = handler(self)  # type: ignore[operator]
        if isinstance(data, dict):
            return {key: value for key, value in data.items() if value is not None}
        return data


class _RequestModel(BaseModel):
    """A write body; unknown fields are rejected before domain logic runs."""

    model_config = ConfigDict(extra="forbid")


class UserSummary(_ResponseModel):
    """The other party in a social-graph view.

    Email, role, and photo are absent: C-001 revision 2 withdraws
    ``UserSummary.photoUrl`` because the photo read is owner-scoped, so another
    person's object key or photo path never leaves the server (NFR-038).
    """

    id: str
    displayName: str


class FriendshipModel(_ResponseModel):
    """One Friendship entity."""

    id: str
    requesterId: str
    addresseeId: str
    status: FriendshipStatus
    shadowConsent: ShadowConsent
    createdAt: datetime
    respondedAt: datetime | None = None


class FriendshipVoiceModel(_ResponseModel):
    """One owner's voice override for one friendship (FEAT-013; Screen 9)."""

    id: str
    userId: str
    friendshipId: str
    tone: ShadowTone
    formality: ShadowFormality
    replyLength: ReplyLength
    emojiUse: EmojiUse
    createdAt: datetime
    updatedAt: datetime


class FriendshipListItem(_ResponseModel):
    """A friendship with the counterpart that owns the other side."""

    friendship: FriendshipModel
    counterpart: UserSummary


class FriendshipPage(BaseModel):
    """Cursor page of the caller's friendships."""

    model_config = ConfigDict(extra="forbid")

    items: list[FriendshipListItem]
    nextCursor: str | None


class InviteView(_ResponseModel):
    """An invitation as its owner sees it; ``tokenHash`` is never returned."""

    id: str
    ownerId: str
    invitedEmail: str | None = None
    status: InviteStatus
    friendshipId: str | None = None
    createdAt: datetime
    expiresAt: datetime
    resolvedAt: datetime | None = None


class InviteSummary(_ResponseModel):
    """The public projection of a pending invitation."""

    id: str
    status: InviteStatus
    expiresAt: datetime


class InviteLink(_ResponseModel):
    """Creation response carrying the plaintext link token once."""

    invite: InviteView
    token: str


class InviteContext(_ResponseModel):
    """Public context for the recipient's consent step."""

    invite: InviteSummary
    inviter: UserSummary


class InvitePage(BaseModel):
    """Cursor page of the owner's invitations, newest first."""

    model_config = ConfigDict(extra="forbid")

    items: list[InviteView]
    nextCursor: str | None


class FriendGroupModel(_ResponseModel):
    """One named friend group."""

    id: str
    ownerId: str
    name: str
    createdAt: datetime


class FriendGroupMemberModel(_ResponseModel):
    """One membership in a friend group."""

    id: str
    groupId: str
    userId: str
    addedAt: datetime


class FriendGroupPage(BaseModel):
    """Cursor page of the owner's friend groups."""

    model_config = ConfigDict(extra="forbid")

    items: list[FriendGroupModel]
    nextCursor: str | None


class FriendGroupMemberPage(BaseModel):
    """Cursor page of one group's memberships."""

    model_config = ConfigDict(extra="forbid")

    items: list[FriendGroupMemberModel]
    nextCursor: str | None


class BlockModel(_ResponseModel):
    """One person's block against another person."""

    id: str
    userId: str
    blockedUserId: str
    createdAt: datetime


class BlockPage(BaseModel):
    """Cursor page of the owner's blocks."""

    model_config = ConfigDict(extra="forbid")

    items: list[BlockModel]
    nextCursor: str | None


class CreateFriendshipRequest(_RequestModel):
    """Send a friend request to an existing account holder."""

    addresseeId: str = Field(min_length=1)


class UpdateFriendshipRequest(_RequestModel):
    """Change the shadow-consent scope of an accepted friendship."""

    shadowConsent: ShadowConsent


class PutFriendshipVoiceRequest(_RequestModel):
    """The four voice fields a friendship override carries, all required."""

    tone: ShadowTone
    formality: ShadowFormality
    replyLength: ReplyLength
    emojiUse: EmojiUse


class DecideFriendshipRequest(_RequestModel):
    """Accept or decline a pending request; consent is required on acceptance."""

    status: Literal["accepted", "declined"]
    shadowConsent: ShadowConsent | None = None

    @model_validator(mode="after")
    def _require_consent_on_acceptance(self) -> DecideFriendshipRequest:
        if self.status == "accepted" and self.shadowConsent is None:
            raise ValueError("shadowConsent is required when accepting a request")
        return self


class CreateInviteRequest(_RequestModel):
    """Create a single-use invitation, optionally addressed to an email."""

    invitedEmail: str | None = Field(default=None, max_length=_EMAIL_MAX_LENGTH)

    @field_validator("invitedEmail")
    @classmethod
    def _validate_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        local, separator, domain = value.strip().partition("@")
        if not separator or not local or "." not in domain or any(c.isspace() for c in value):
            raise ValueError("invitedEmail must be an email address")
        return value.strip()


class ResolveInviteRequest(_RequestModel):
    """The consent scope the recipient records when resolving an invite."""

    shadowConsent: ShadowConsent


class DeclineInviteResponse(_ResponseModel):
    """The consumed invitation and the declined friendship a decline produces.

    C-001 revision 7 closes both records in one transaction and records no reason, so the
    requester sees only that the request closed (FEAT-003, Flow 2 alternate path A).
    """

    invite: InviteSummary
    friendship: FriendshipModel


class CreateFriendGroupRequest(_RequestModel):
    """Create a named friend group."""

    name: str = Field(min_length=1, max_length=_GROUP_NAME_MAX_LENGTH)

    @field_validator("name", mode="before")
    @classmethod
    def _strip_name(cls, value: object) -> object:
        # Trim before the length bound and the duplicate check so surrounding
        # whitespace never reaches the stored label (FEAT-005, Screen 25).
        if isinstance(value, str):
            return value.strip()
        return value


class UpdateFriendGroupRequest(CreateFriendGroupRequest):
    """Rename an existing friend group."""


class AddFriendGroupMemberRequest(_RequestModel):
    """Add one user to a friend group."""

    userId: str = Field(min_length=1)


class CreateBlockRequest(_RequestModel):
    """Block one person."""

    blockedUserId: str = Field(min_length=1)
