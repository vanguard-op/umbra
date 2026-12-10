"""Pydantic mirrors of the entity schemas the turn boundary reads (C-003).

Properties, enums, and constraints come from ``docs/Umbra/schema.md``; this
module only mirrors them. No model here adds a field the specification does not
define, except the transport-only client views marked as such.
"""

from __future__ import annotations

from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

SenderType = Literal["human", "shadow", "system"]
ThreadKind = Literal["shadow_shadow", "owner_shadow"]
ThreadStatus = Literal["active", "paused", "closed"]
DisclosureState = Literal["labeled", "acknowledged"]
MemoryKind = Literal["preference", "boundary", "relationship", "fact"]
MemoryStatus = Literal["proposed", "active", "corrected", "deleted"]
ActionCategory = Literal["messaging", "scheduling", "purchase", "data_share"]
ActionTargetService = Literal["email", "calendar", "stripe", "none"]
RiskLevel = Literal["low", "medium", "high"]
ActionStatus = Literal[
    "proposed",
    "approved",
    "authenticating",
    "executed",
    "denied",
    "failed",
    "undone",
    "cancelled",
]
PolicyScopeType = Literal["global", "category", "relationship", "group"]
PolicyActionCategory = Literal["messaging", "scheduling", "purchases", "data_sharing"]
PolicyDecision = Literal["allow", "ask", "block"]
ShadowConsent = Literal["none", "one_time", "persistent"]
TonePreset = Literal["plain", "warm", "formal"]
ShadowFormality = Literal["casual", "neutral", "formal"]
ReplyLength = Literal["brief", "balanced", "detailed"]
EmojiUse = Literal["never", "sparing", "frequent"]
ParticipantRole = Literal["owner", "recipient", "observer"]


class _Entity(BaseModel):
    """Entity models reject fields the specification does not declare."""

    model_config = ConfigDict(extra="forbid")


class ThreadParticipant(_Entity):
    """One person's membership in one thread."""

    id: str
    threadId: str
    userId: str
    role: ParticipantRole
    joinedAt: AwareDatetime


class Thread(_Entity):
    """One conversation between two shadows or between an owner and a shadow."""

    id: str
    kind: ThreadKind
    status: ThreadStatus
    pauseCauses: list[str] = Field(default_factory=list)
    pausedByUserId: str | None = None
    pausedAt: AwareDatetime | None = None
    disclosureState: DisclosureState
    createdAt: AwareDatetime
    lastMessageAt: AwareDatetime
    closedAt: AwareDatetime | None = None


class Message(_Entity):
    """One message in a thread."""

    id: str
    threadId: str
    senderType: SenderType
    senderUserId: str | None = None
    senderShadowId: str | None = None
    body: str = Field(max_length=4000)
    disclosureLabel: str = Field(max_length=120)
    status: Literal["sent", "delivered", "failed"]
    memoryOutcome: (
        Literal["proposed", "nothing_extracted", "limited"] | None
    ) = None
    createdAt: AwareDatetime


class ShadowMemory(_Entity):
    """One fact, preference, boundary, or relationship note a shadow may use."""

    id: str
    shadowId: str
    kind: MemoryKind
    content: str = Field(max_length=500)
    sourceThreadId: str | None = None
    confidence: float = Field(ge=0, le=1)
    status: MemoryStatus
    createdAt: AwareDatetime
    updatedAt: AwareDatetime


class Connection(_Entity):
    """One linked external account grant."""

    id: str
    userId: str
    provider: Literal["google", "microsoft"]
    scopes: str = Field(max_length=500)
    status: Literal["active", "revoked", "error"]
    tokenRef: str
    connectedAt: AwareDatetime
    revokedAt: AwareDatetime | None = None


class MessagingParameters(_Entity):
    """Payload for a messaging action (Action.parameters, FEAT-006)."""

    recipient: str = Field(max_length=320)
    subject: str = Field(max_length=200)
    body: str = Field(max_length=4000)


class SchedulingParameters(_Entity):
    """Payload for a scheduling action (Action.parameters, FEAT-006)."""

    title: str = Field(max_length=200)
    startsAt: AwareDatetime
    endsAt: AwareDatetime
    participants: list[str] = Field(min_length=1)
    location: str | None = Field(default=None, max_length=300)


class PurchaseParameters(_Entity):
    """Payload for a purchase paid through Stripe (Action.parameters, FEAT-006)."""

    merchant: str = Field(max_length=120)
    amountCents: int = Field(ge=1)
    currency: str = Field(pattern=r"^[A-Z]{3}$")


class DataShareParameters(_Entity):
    """Payload for a data share action (Action.parameters, FEAT-006)."""

    recipient: str = Field(max_length=320)
    dataDescription: str = Field(max_length=500)
    purpose: str = Field(max_length=300)


ActionParameters = (
    MessagingParameters
    | SchedulingParameters
    | PurchaseParameters
    | DataShareParameters
)


class ActionVersion(_Entity):
    """One immutable snapshot of an action's plan (Action.versions, C-003)."""

    versionNumber: int = Field(ge=1)
    source: Literal["proposed", "approved"]
    description: str = Field(max_length=500)
    parameters: ActionParameters
    costCents: int = Field(ge=0)
    createdAt: AwareDatetime


class Action(_Entity):
    """One proposed or executed action a shadow takes on the owner's behalf."""

    id: str
    threadId: str
    actorShadowId: str
    ownerUserId: str
    category: ActionCategory
    targetService: ActionTargetService
    description: str = Field(max_length=500)
    parameters: ActionParameters
    riskLevel: RiskLevel
    status: ActionStatus
    reversible: bool
    costCents: int = Field(ge=0)
    externalReference: str | None = None
    versions: list[ActionVersion] = Field(min_length=1, max_length=2)
    createdAt: AwareDatetime
    executedAt: AwareDatetime | None = None


class PolicyRule(_Entity):
    """One owner rule that maps an action category and scope to a decision."""

    id: str
    userId: str
    scopeType: PolicyScopeType
    scopeId: str | None = None
    actionCategory: PolicyActionCategory
    decision: PolicyDecision
    spendLimitCents: int | None = Field(default=None, ge=0)
    quietStart: str | None = None
    quietEnd: str | None = None
    createdAt: AwareDatetime
    updatedAt: AwareDatetime


class FriendCandidate(_Entity):
    """One friend the owner's shadow may name in a thread proposal (C-005).

    Transport-only view of an accepted friendship and the person it reaches,
    read from the owner-shadow thread context so a proposal never names a
    friendship the owner does not hold. C-005 revision 5 carries the recipient's
    name, the consent scope, the blocked state, and the owner's groups that
    contain the recipient.
    """

    friendshipId: str = Field(min_length=1)
    recipientUserId: str = Field(min_length=1)
    recipientDisplayName: str = Field(min_length=1, max_length=80)
    shadowConsent: ShadowConsent
    blocked: bool
    groupIds: list[str] = Field(default_factory=list)
    openThreadId: str | None = None
    openThreadStatus: ThreadStatus | None = None
    openThreadLastMessageAt: AwareDatetime | None = None
    pendingProposalId: str | None = None


class ThreadView(BaseModel):
    """The one thread, its participants, and its history a turn is assembled from.

    C-005 revision 2 carries the friendship consent scope, both participant
    display names, the running shadow's identity, name, and tone, the
    first-message flag, and the relationship and group scope a policy decision
    carries back. C-005 revision 5 adds the owner's friend candidates on an
    owner-shadow thread, which a thread proposal may name and may not invent.
    ``ownerUserId`` is the only member derived here, from the owner participant
    the context already includes.
    """

    model_config = ConfigDict(extra="forbid")

    thread: Thread
    participants: list[ThreadParticipant] = Field(default_factory=list, max_length=20)
    messages: list[Message] = Field(default_factory=list, max_length=200)
    shadowConsent: ShadowConsent | None
    friendshipId: str | None = None
    groupIds: list[str] = Field(default_factory=list)
    friendCandidates: list[FriendCandidate] = Field(default_factory=list)
    ownerDisplayName: str = Field(min_length=1, max_length=80)
    recipientDisplayName: str | None = Field(default=None, min_length=1, max_length=80)
    shadowName: str = Field(min_length=1, max_length=40)
    firstShadowMessage: bool
    shadowId: str = Field(min_length=1)
    ownerUserId: str | None = None
    tone: TonePreset
