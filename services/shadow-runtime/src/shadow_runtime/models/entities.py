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
ActionTargetService = Literal["email", "calendar", "none"]
RiskLevel = Literal["low", "medium", "high"]
ActionStatus = Literal[
    "proposed", "approved", "denied", "executed", "failed", "undone", "cancelled"
]
PolicyScopeType = Literal["global", "category", "relationship", "group"]
PolicyActionCategory = Literal["messaging", "scheduling", "purchases", "data_sharing"]
PolicyDecision = Literal["allow", "ask", "block"]
ShadowConsent = Literal["none", "one_time", "persistent"]


class _Entity(BaseModel):
    """Entity models reject fields the specification does not declare."""

    model_config = ConfigDict(extra="forbid")


class Thread(_Entity):
    """One conversation between two shadows or between an owner and a shadow."""

    id: str
    kind: ThreadKind
    status: ThreadStatus
    disclosureState: DisclosureState
    createdAt: AwareDatetime
    lastMessageAt: AwareDatetime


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


class Action(_Entity):
    """One proposed or executed action a shadow takes on the owner's behalf."""

    id: str
    threadId: str
    actorShadowId: str
    ownerUserId: str
    category: ActionCategory
    targetService: ActionTargetService
    description: str = Field(max_length=500)
    riskLevel: RiskLevel
    status: ActionStatus
    reversible: bool
    costCents: int = Field(ge=0)
    externalReference: str | None = None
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


class ThreadView(BaseModel):
    """Transport-only view the Conversation Service returns for intake.

    The entity ``Thread`` does not carry consent or display names, but intake needs
    both to refuse an inactive or unconsented thread and to render disclosure.
    These fields are resolved by the owning domain service and never persisted by
    the runtime.
    """

    model_config = ConfigDict(extra="forbid")

    thread: Thread
    shadowConsent: ShadowConsent | None = None
    ownerDisplayName: str = Field(min_length=1, max_length=80)
    shadowName: str = Field(min_length=1, max_length=40)
    firstShadowMessage: bool


class MessageList(BaseModel):
    """Transport-only message-history envelope from the Conversation Service."""

    model_config = ConfigDict(extra="forbid")

    messages: list[Message]


class PolicyDecisionView(BaseModel):
    """Transport-only Policy Engine decision the turn context names."""

    model_config = ConfigDict(extra="forbid")

    id: str
    decision: PolicyDecision
    actionCategory: PolicyActionCategory | None = None
    reason: str | None = None


class SafetyClassification(BaseModel):
    """Transport-only classification the Safety Service returns (FEAT-011).

    ``rationale`` carries no personal data by contract; the runtime never logs it.
    """

    model_config = ConfigDict(extra="forbid")

    category: str | None = None
    severity: float = Field(ge=0, le=1)
    rationale: str = ""
