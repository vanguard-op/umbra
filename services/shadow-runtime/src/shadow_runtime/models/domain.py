"""C-005 domain-context wire models.

The Shadow Runtime reads thread context, memories, one policy decision, and one
safety classification from the API domain services. Field names, required sets,
enums, and constraints mirror ``.contracts/api/C-005-shadow-runtime-domain-context.yaml``;
this module only mirrors them and adds no behavior.
"""

from __future__ import annotations

from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from shadow_runtime.models.entities import (
    ActionCategory,
    ActionTargetService,
    FriendCandidate,
    MemoryKind,
    Message,
    PolicyDecision,
    RiskLevel,
    SenderType,
    ShadowConsent,
    ShadowMemory,
    Thread,
    ThreadParticipant,
    TonePreset,
)


class _DomainModel(BaseModel):
    """Every C-005 object forbids undeclared fields."""

    model_config = ConfigDict(extra="forbid")


class ThreadContextRequest(_DomainModel):
    """One request for the thread context a turn needs."""

    threadId: str = Field(min_length=1)
    messageLimit: int = Field(ge=1, le=200)
    beforeMessageId: str | None = None


class ThreadContextResponse(_DomainModel):
    """The thread, its participants, recent messages, and disclosure context.

    C-005 revision 2 carries every fact the disclosure gate labels a message
    with, so a turn never invents an owner or agent label, and the relationship
    and group scope the runtime passes on a policy decision. ``recipientDisplayName``,
    ``shadowConsent``, and ``friendshipId`` are absent values for an
    ``owner_shadow`` thread but remain required members of the response.
    C-005 revision 5 adds the owner's friend candidates, empty for a
    ``shadow_shadow`` thread; they default to empty so a context that predates
    the member still validates as having no candidate.
    """

    thread: Thread
    participants: list[ThreadParticipant] = Field(max_length=20)
    messages: list[Message] = Field(max_length=200)
    ownerDisplayName: str = Field(min_length=1, max_length=80)
    recipientDisplayName: str | None = Field(min_length=1, max_length=80)
    shadowConsent: ShadowConsent | None
    friendshipId: str | None = Field(min_length=1)
    groupIds: list[str]
    friendCandidates: list[FriendCandidate] = Field(default_factory=list)
    shadowId: str = Field(min_length=1)
    shadowName: str = Field(min_length=1, max_length=40)
    shadowTone: TonePreset
    firstShadowMessage: bool
    generatedAt: AwareDatetime


class MemoryRetrievalRequest(_DomainModel):
    """One request for the active memories a turn may use."""

    shadowId: str = Field(min_length=1)
    threadId: str = Field(min_length=1)
    query: str = Field(min_length=1, max_length=4000)
    limit: int = Field(ge=1, le=50)
    kinds: list[MemoryKind] | None = Field(default=None, max_length=4)


class RetrievedMemory(_DomainModel):
    """One active memory with its relevance to the retrieval text."""

    memory: ShadowMemory
    relevance: float = Field(ge=0, le=1)


class MemoryRetrievalResponse(_DomainModel):
    """The active memories the turn may use, in rank order."""

    memories: list[RetrievedMemory] = Field(max_length=50)


class ProposedAction(_DomainModel):
    """The Action-shaped proposal the Policy Engine evaluates; never executed."""

    category: ActionCategory
    targetService: ActionTargetService
    description: str = Field(min_length=1, max_length=500)
    riskLevel: RiskLevel
    costCents: int = Field(ge=0)


class PolicyDecisionScope(_DomainModel):
    """The relationship and group scope a proposed action is evaluated within.

    The scope carries only what the thread context returned: the friendship the
    thread runs under and the owner friend groups that contain the other
    participant. An absent scope leaves only category- and global-scoped rules
    able to match; the engine never infers a scope the caller did not pass.
    """

    friendshipId: str | None = Field(default=None, min_length=1)
    groupIds: list[str] = Field(default_factory=list)


class PolicyDecisionRequest(_DomainModel):
    """One proposed action to evaluate against the owner's current rules."""

    ownerUserId: str = Field(min_length=1)
    actorShadowId: str = Field(min_length=1)
    threadId: str = Field(min_length=1)
    scope: PolicyDecisionScope | None = None
    proposedAction: ProposedAction


class PolicyDecisionResponse(_DomainModel):
    """One deterministic policy decision with the rule that produced it."""

    decisionId: str = Field(min_length=1)
    decision: PolicyDecision
    matchedRuleId: str | None = None
    approvalWindowMinutes: int | None = Field(default=None, ge=1)
    reason: str = Field(max_length=300)
    evaluatedAt: AwareDatetime


class SafetyCheckRequest(_DomainModel):
    """One message to classify before delivery."""

    threadId: str = Field(min_length=1)
    senderType: SenderType
    direction: Literal["incoming", "outgoing"]
    body: str = Field(max_length=4000)
    participantAgeStatus: Literal["adult", "minor", "unknown"]


class SafetyCheckResponse(_DomainModel):
    """One risk classification and the delivery decision it produces."""

    decision: Literal["allow", "hold", "block"]
    riskCategory: Literal[
        "none", "self_harm", "suicide", "violence", "sexual_content_minors", "coercion"
    ]
    severity: float = Field(ge=0, le=1)
    rationale: str = Field(max_length=500)
    checkedAt: AwareDatetime


class DomainProblem(_DomainModel):
    """RFC 9457 problem details with the internal domain-context failure class."""

    type: str
    title: str
    status: int = Field(ge=100, le=599)
    detail: str
    instance: str | None = None
    correlationId: str
    code: Literal["malformed_request", "not_found", "dependency_unavailable", "rate_limited"]


__all__ = [
    "DomainProblem",
    "MemoryRetrievalRequest",
    "MemoryRetrievalResponse",
    "PolicyDecisionRequest",
    "PolicyDecisionResponse",
    "PolicyDecisionScope",
    "ProposedAction",
    "RetrievedMemory",
    "SafetyCheckRequest",
    "SafetyCheckResponse",
    "ThreadContextRequest",
    "ThreadContextResponse",
]
