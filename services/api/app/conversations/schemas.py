"""Request and response schemas for conversations (C-001, C-003, C-005).

Entity projections reuse the property names ``docs/Umbra/schema.md`` declares and
the transport envelopes the frozen contracts add. Optional entity properties are
omitted from a response rather than sent as ``null``; a page's ``nextCursor`` is
the one nullable field C-001 requires. The internal C-003 and C-005 models mirror
their contract field names so the Shadow Runtime sees the declared wire shape.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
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
    ActionClass,
    DisclosureState,
    EmojiUse,
    MessageHoldCategory,
    MessageHoldStatus,
    MessageStatus,
    ParticipantRole,
    ReplyLength,
    RiskLevel,
    SenderType,
    ShadowConsent,
    ShadowFormality,
    ShadowStatus,
    ShadowTone,
    TargetService,
    ThreadKind,
    ThreadProposalStatus,
    ThreadStatus,
)

_MESSAGE_MAX_LENGTH = 4000
_DISCLOSURE_LABEL_MAX_LENGTH = 120
_SEARCH_MAX_LENGTH = 200
_CURSOR_MAX_LENGTH = 512
# The Session.title bound the specification declares; the conversation list
# truncates the owner's first message to it (C-001 revision 23, FEAT-004).
_SESSION_TITLE_MAX_LENGTH = 80

# What the shadow did with the owner statement the reply answers (C-003 revision
# 5, FEAT-002). ``None`` means the turn ran no extraction, which is the wire
# shape for a reply that is not an owner-shadow answer.
MemoryOutcome = Literal["proposed", "nothing_extracted", "limited"]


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
    """The other party in a conversation view. Email and role are absent."""

    id: str
    displayName: str
    photoUrl: str | None = None


class ShadowModel(_ResponseModel):
    """The full ``Shadow`` projection ``ThreadDetail`` carries (C-001).

    The voice fields let Screen 8 name the voice in use and tell a friend's
    override from the shadow voice, so the projection matches ``Shadow`` rather
    than a partial summary (FEAT-013, C-001 revision 16).
    """

    id: str
    userId: str
    name: str
    tone: ShadowTone
    formality: ShadowFormality
    replyLength: ReplyLength
    emojiUse: EmojiUse
    status: ShadowStatus
    modelVersion: str
    createdAt: datetime


def thread_pause_causes(status: ThreadStatus, causes: list[str]) -> list[str]:
    """The causes holding a thread (C-001 revision 14).

    A thread recorded as paused before the causes existed carries the safety
    cause, so an old row never reads as paused with nothing holding it.
    """
    if causes:
        return list(causes)
    return ["safety"] if status == ThreadStatus.PAUSED else []


class ThreadModel(_ResponseModel):
    """One Thread entity."""

    id: str
    kind: ThreadKind
    status: ThreadStatus
    pauseCauses: list[str]
    pausedByUserId: str | None
    pausedAt: datetime | None
    disclosureState: DisclosureState
    createdAt: datetime
    lastMessageAt: datetime
    # The moment the thread entered closed, fixed once set; omitted while the
    # thread is active or paused (C-001 revision 19, FEAT-004).
    closedAt: datetime | None = None


class ThreadParticipantModel(_ResponseModel):
    """One person's membership in one thread."""

    id: str
    threadId: str
    userId: str
    role: ParticipantRole
    joinedAt: datetime


class MessageHoldModel(_ResponseModel):
    """The safety hold a withheld message carries (FEAT-011; MessageHold).

    This is the internal and staff projection: staff review needs the reviewer
    identity. The sender-facing projection is :class:`MessageHoldView`.
    """

    id: str
    messageId: str
    category: MessageHoldCategory
    severity: float | None = Field(default=None, ge=0, le=1)
    reason: str = Field(max_length=300)
    status: MessageHoldStatus
    reviewedByUserId: str | None = None
    reviewedAt: datetime | None = None
    createdAt: datetime


class MessageHoldView(_ResponseModel):
    """The sender-facing MessageHold projection (C-001, FEAT-011, Screen 8).

    ``reviewedByUserId`` is deliberately absent so reviewer identity never
    reaches the owner. Category, severity, reason, status, and timestamps stay.
    """

    id: str
    messageId: str
    category: MessageHoldCategory
    severity: float | None = Field(default=None, ge=0, le=1)
    reason: str = Field(max_length=300)
    status: MessageHoldStatus
    reviewedAt: datetime | None = None
    createdAt: datetime


class MessageModel(_ResponseModel):
    """One Message in a thread; the safety hold is projected beside it."""

    id: str
    threadId: str
    senderType: SenderType
    senderUserId: str | None = None
    senderShadowId: str | None = None
    body: str
    disclosureLabel: str
    status: MessageStatus
    memoryOutcome: str | None = None
    createdAt: datetime


class ThreadMessage(_ResponseModel):
    """One Message with the hold reviewing it when the gate withheld it (C-001).

    The envelope keeps Message and MessageHold as sibling projections so a held
    message carries its case detail without nesting it inside ``Message``.
    """

    message: MessageModel
    hold: MessageHoldView | None = None


class PendingDecision(_ResponseModel):
    """The decision that makes a conversation row wait on its owner (C-001 rev 13).

    Transport-only. The row shows the action's description, category, cost, a
    purchase's currency, and the expiry, and reads nothing else out of the
    action's parameters (FEAT-007, Screen 7).
    """

    approvalId: str
    actionDescription: str = Field(max_length=500)
    actionCategory: ActionClass
    costCents: int = Field(ge=0)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    expiresAt: datetime


class ThreadListItem(BaseModel):
    """A thread with the counterpart, last message, and pending decision.

    ``pendingDecision`` is required and null when the thread is not waiting, so a
    client can tell "no decision" from a missing field. ``title`` is the
    transport-only session label C-001 revision 23 adds: the owner's first human
    message truncated to the Session.title bound, null on a friend thread or
    before the owner writes in the session. It stays present as null so the
    client reads "New chat" rather than inferring it from a missing key. The
    other optional projections stay omitted, as the rest of C-001 requires.
    """

    model_config = ConfigDict(extra="forbid")

    thread: ThreadModel
    title: str | None = Field(max_length=_SESSION_TITLE_MAX_LENGTH)
    counterpart: UserSummary | None = None
    lastMessage: ThreadMessage | None = None
    waitingForOwner: bool
    pendingDecision: PendingDecision | None

    @model_serializer(mode="wrap")
    def _drop_unset_but_keep_required_nulls(self, handler: object) -> object:
        data = handler(self)  # type: ignore[operator]
        if isinstance(data, dict):
            return {
                key: value
                for key, value in data.items()
                if value is not None or key in {"pendingDecision", "title"}
            }
        return data


class ThreadPage(BaseModel):
    """Cursor page of the caller's threads, newest activity first."""

    model_config = ConfigDict(extra="forbid")

    items: list[ThreadListItem]
    nextCursor: str | None


class ThreadProposalModel(_ResponseModel):
    """One thread the owner's shadow proposes to open with a friend (FEAT-004).

    ``threadId`` and ``decidedAt`` stay null while the proposal waits, so the
    response omits them until the owner sends or cancels it (C-001 revision 21).
    """

    id: str
    ownerUserId: str
    friendshipId: str
    recipientUserId: str
    draftBody: str = Field(max_length=_MESSAGE_MAX_LENGTH)
    status: ThreadProposalStatus
    threadId: str | None = None
    createdAt: datetime
    decidedAt: datetime | None = None


class ThreadProposalCard(_ResponseModel):
    """A proposal with the friend and consent state the card shows.

    Transport-only: the recipient summary, live consent, policy decision, and
    the spawned thread are read beside the ThreadProposal so Screen 8 renders
    Send, Edit, Cancel, or the policy-blocked state without a second request
    (FEAT-004, Screen 8, C-001 revision 21).
    """

    proposal: ThreadProposalModel
    recipient: UserSummary
    shadowConsent: ShadowConsent
    policyBlocked: bool
    policyReason: str | None = None
    thread: ThreadModel | None = None


class ThreadProposalSendResult(_ResponseModel):
    """The confirmed proposal, the thread it opened, and its first message."""

    proposal: ThreadProposalModel
    thread: ThreadModel
    message: MessageModel


class ThreadDetail(_ResponseModel):
    """The thread, its participant rows, and the projections the header needs."""

    thread: ThreadModel
    participants: list[ThreadParticipantModel]
    users: list[UserSummary]
    shadows: list[ShadowModel]
    # The owner's proposals, newest first; present only on the owner's shadow
    # conversation and absent on a friend thread (C-001 revision 21, Screen 8).
    proposals: list[ThreadProposalCard] | None = None


class MessagePage(BaseModel):
    """Cursor page of a thread's messages, newest first."""

    model_config = ConfigDict(extra="forbid")

    items: list[ThreadMessage]
    nextCursor: str | None


class CreateThreadRequest(_RequestModel):
    """Open a thread from a consented friendship or for the owner's own shadow."""

    kind: ThreadKind
    friendshipId: str | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def _friendship_matches_kind(self) -> CreateThreadRequest:
        if self.kind is ThreadKind.SHADOW_SHADOW and self.friendshipId is None:
            raise ValueError("friendshipId is required for a shadow_shadow thread")
        if self.kind is ThreadKind.OWNER_SHADOW and self.friendshipId is not None:
            raise ValueError("friendshipId is not used for an owner_shadow thread")
        return self


class UpdateThreadRequest(_RequestModel):
    """Pause, resume, close, or acknowledge the disclosure on a thread."""

    status: ThreadStatus | None = None
    disclosureState: DisclosureState | None = None

    @model_validator(mode="after")
    def _require_a_field(self) -> UpdateThreadRequest:
        if self.status is None and self.disclosureState is None:
            raise ValueError("At least one of status or disclosureState is required.")
        return self


class CreateMessageRequest(_RequestModel):
    """Send a human message into a thread the caller participates in."""

    body: str = Field(min_length=1, max_length=_MESSAGE_MAX_LENGTH)

    @field_validator("body")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("body must not be blank")
        return value


class UpdateThreadProposalRequest(_RequestModel):
    """Edit the draft a proposal would send; only while it is proposed."""

    draftBody: str = Field(min_length=1, max_length=_MESSAGE_MAX_LENGTH)

    @field_validator("draftBody")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("draftBody must not be blank")
        return value


# -- C-003: Shadow Runtime turn -------------------------------------------------


class TurnContext(BaseModel):
    """Transport-only references the runtime resolves through typed clients."""

    model_config = ConfigDict(extra="forbid")

    memoryIds: list[str] = Field(default_factory=list, max_length=50)
    policyDecisionId: str | None = None
    connectionIds: list[str] | None = Field(default=None, max_length=20)


class TurnRequest(BaseModel):
    """One turn submitted to the Shadow Runtime (C-003)."""

    model_config = ConfigDict(extra="forbid")

    capability: Literal["conversation", "memory_extraction", "action_planning", "tone_preview"]
    threadId: str = Field(min_length=1)
    triggeringMessageId: str = Field(min_length=1)
    senderType: SenderType
    context: TurnContext
    idempotencyKey: str = Field(min_length=1, max_length=255)


class TurnReply(BaseModel):
    """A draft shadow reply the runtime gates before this service persists it."""

    model_config = ConfigDict(extra="forbid")

    body: str = Field(min_length=1, max_length=_MESSAGE_MAX_LENGTH)
    intent: Literal["question", "proposal", "confirmation", "handoff"]
    disclosureLabel: str = Field(min_length=1, max_length=_DISCLOSURE_LABEL_MAX_LENGTH)
    # C-003 revision 5 makes the outcome optional on the wire: a turn that ran
    # no extraction replays without the member, and its absence means null.
    memoryOutcome: MemoryOutcome | None = None


class TurnHandoff(BaseModel):
    """The runtime's decision to return the conversation to the owner."""

    model_config = ConfigDict(extra="forbid")

    reason: Literal["low_confidence", "model_refusal", "policy_blocked", "owner_requested"]
    notifyOwner: bool


class TurnActionProposal(BaseModel):
    """An Action-shaped proposal the runtime never executes.

    The vocabulary is the Action entity's (``docs/Umbra/schema.md``), so the
    proposal can be recorded without a translation table. ``approvalRequired`` is
    transport-only: the actions module re-evaluates policy before it records an
    Approval.
    """

    model_config = ConfigDict(extra="forbid")

    category: ActionClass
    targetService: TargetService
    description: str = Field(min_length=1, max_length=500)
    riskLevel: RiskLevel
    reversible: bool
    costCents: int = Field(ge=0)
    approvalRequired: bool


class TurnThreadProposal(BaseModel):
    """The friend thread a conversation turn asks the owner to approve.

    The result only proposes; the Conversation Service persists it and sends
    nothing until the owner confirms it (C-003 revision 8, FEAT-004).
    """

    model_config = ConfigDict(extra="forbid")

    friendshipId: str = Field(min_length=1)
    recipientUserId: str = Field(min_length=1)
    draftBody: str = Field(min_length=1, max_length=_MESSAGE_MAX_LENGTH)
    shadowConsent: ShadowConsent


class TurnVersionStamps(BaseModel):
    """Reproduction stamps carried on every completed turn."""

    model_config = ConfigDict(extra="forbid")

    runtimeVersion: str
    adkVersion: str
    promptVersion: str
    templateVersion: str
    toolSchemaVersion: str
    modelVersion: str
    policyDecisionId: str | None = None


class TurnResult(BaseModel):
    """One typed C-003 result; ``resultType`` selects the populated field."""

    model_config = ConfigDict(extra="forbid")

    turnId: str = Field(min_length=1)
    resultType: Literal[
        "reply",
        "memory_candidates",
        "action_proposal",
        "thread_proposal",
        "handoff",
    ]
    reply: TurnReply | None = None
    memoryCandidates: list[dict[str, object]] | None = Field(default=None, max_length=20)
    actionProposal: TurnActionProposal | None = None
    threadProposal: TurnThreadProposal | None = None
    handoff: TurnHandoff | None = None
    confidence: float = Field(ge=0, le=1)
    versionStamps: TurnVersionStamps


class TurnProblem(BaseModel):
    """RFC 9457 problem details with the internal C-003 error code."""

    model_config = ConfigDict(extra="forbid")

    type: str
    title: str
    status: int
    detail: str
    instance: str | None = None
    correlationId: str
    code: str


# -- C-005: Shadow Runtime domain context ---------------------------------------


class ProblemCode(StrEnum):
    """The typed failure classes C-005 declares."""

    MALFORMED_REQUEST = "malformed_request"
    NOT_FOUND = "not_found"
    DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
    RATE_LIMITED = "rate_limited"


class DomainProblem(BaseModel):
    """RFC 9457 problem details with C-005's failure code."""

    model_config = ConfigDict(extra="forbid")

    type: str
    title: str
    status: int = Field(ge=100, le=599)
    detail: str
    instance: str | None = None
    correlationId: str
    code: ProblemCode


class ThreadContextRequest(BaseModel):
    """One request for the thread context a turn needs (C-005)."""

    model_config = ConfigDict(extra="forbid")

    threadId: str = Field(min_length=1)
    messageLimit: int = Field(ge=1, le=200)
    beforeMessageId: str | None = Field(default=None, min_length=1)


class FriendCandidate(BaseModel):
    """One friend the owner's shadow may name in a thread proposal (C-005).

    C-005 revision 5 carries every accepted friendship the owner participates
    in, with the recipient's name, the consent scope, the blocked state, and the
    owner's groups that contain the recipient, so a proposal never invents a
    friend. C-005 revision 6 adds the friend's open thread and pending dispatch, so
    the harness continues or reports that state instead of dispatching a second.
    Transport-only; no entity is created for a turn.
    """

    model_config = ConfigDict(extra="forbid")

    friendshipId: str = Field(min_length=1)
    recipientUserId: str = Field(min_length=1)
    recipientDisplayName: str = Field(min_length=1, max_length=80)
    shadowConsent: ShadowConsent
    blocked: bool
    groupIds: list[str]
    openThreadId: str | None
    openThreadStatus: ThreadStatus | None
    openThreadLastMessageAt: datetime | None
    pendingProposalId: str | None


class ThreadContextResponse(BaseModel):
    """The thread, participants, recent messages, and label context (C-005 rev 7).

    The context carries the facts the runtime labels a message with; it no
    longer carries a first-message flag, because the runtime never prepends a
    disclosure and the message header identifies the agent (FEAT-009).
    """

    model_config = ConfigDict(extra="forbid")

    thread: ThreadModel
    participants: list[ThreadParticipantModel] = Field(max_length=20)
    messages: list[MessageModel] = Field(max_length=200)
    ownerDisplayName: str = Field(min_length=1, max_length=80)
    recipientDisplayName: str | None
    shadowConsent: ShadowConsent | None
    friendshipId: str | None
    groupIds: list[str]
    friendCandidates: list[FriendCandidate]
    shadowId: str = Field(min_length=1)
    shadowName: str = Field(min_length=1, max_length=40)
    shadowTone: ShadowTone
    generatedAt: datetime


class SessionMessageSearchRequest(_RequestModel):
    """One request for a session's matching messages (C-005 revision 6).

    ``threadId`` names the session; before separate sessions ship, the
    owner-shadow thread is the session (FEAT-004, Flow 12).
    """

    threadId: str = Field(min_length=1)
    query: str = Field(min_length=1, max_length=_SEARCH_MAX_LENGTH)
    limit: int = Field(ge=1, le=50)


class SessionMessageSearchResponse(BaseModel):
    """The named session's matching messages, newest first (C-005 revision 6)."""

    model_config = ConfigDict(extra="forbid")

    messages: list[MessageModel] = Field(max_length=50)


__all__ = [
    "CreateMessageRequest",
    "CreateThreadRequest",
    "DomainProblem",
    "FriendCandidate",
    "MemoryOutcome",
    "MessageHoldModel",
    "MessageHoldView",
    "MessageModel",
    "MessagePage",
    "PendingDecision",
    "ProblemCode",
    "SessionMessageSearchRequest",
    "SessionMessageSearchResponse",
    "ShadowModel",
    "ThreadContextRequest",
    "ThreadContextResponse",
    "ThreadDetail",
    "ThreadListItem",
    "ThreadMessage",
    "ThreadModel",
    "ThreadPage",
    "ThreadParticipantModel",
    "ThreadProposalCard",
    "ThreadProposalModel",
    "ThreadProposalSendResult",
    "TurnActionProposal",
    "TurnContext",
    "TurnHandoff",
    "TurnProblem",
    "TurnReply",
    "TurnRequest",
    "TurnResult",
    "TurnThreadProposal",
    "TurnVersionStamps",
    "UpdateThreadProposalRequest",
    "UpdateThreadRequest",
    "UserSummary",
]
