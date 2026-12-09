"""C-003 request, result, and problem models.

Field names, required sets, enums, and constraints mirror the frozen contract
``.contracts/api/C-003-shadow-runtime-turn.yaml``. Transport-only fields are
never written to session state or logs. A tone-preview request carries its voice
instead of a thread and records nothing (C-003 revision 6, FEAT-013).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from shadow_runtime.models.entities import (
    ActionVersion,
    EmojiUse,
    ReplyLength,
    SenderType,
    ShadowConsent,
    ShadowFormality,
    TonePreset,
)


class _ContractModel(BaseModel):
    """Every C-003 object forbids undeclared fields."""

    model_config = ConfigDict(extra="forbid")


class TurnContext(_ContractModel):
    """Transport-only references the runtime resolves through its typed clients."""

    memoryIds: list[str] = Field(max_length=50)
    policyDecisionId: str | None = None
    connectionIds: list[str] | None = Field(default=None, max_length=20)


Capability = Literal["conversation", "memory_extraction", "action_planning", "tone_preview"]

# What one reply did with the owner statement it answers (C-003 revision 4).
MemoryOutcome = Literal["proposed", "nothing_extracted", "limited"]


class TonePreviewVoice(_ContractModel):
    """The four Shadow voice fields a tone preview is generated from (FEAT-013).

    Transport-only carrier: the runtime renders the values into the tone prompt
    and persists none of them.
    """

    tone: TonePreset
    formality: ShadowFormality
    replyLength: ReplyLength
    emojiUse: EmojiUse


class TurnRequest(_ContractModel):
    """One turn to run through the Shadow Runtime pipeline (C-003 revision 6).

    A thread turn carries the thread, the triggering message, the sender type,
    the context references, and the turn idempotency key. A tone preview carries
    the four voice values instead and no thread references: it runs the tone
    capability without reading thread context and records no turn.
    """

    capability: Capability
    threadId: str | None = Field(default=None, min_length=1)
    triggeringMessageId: str | None = Field(default=None, min_length=1)
    senderType: SenderType | None = None
    context: TurnContext | None = None
    idempotencyKey: str | None = Field(default=None, min_length=1, max_length=255)
    voice: TonePreviewVoice | None = None

    @model_validator(mode="after")
    def _shape_matches_the_capability(self) -> TurnRequest:
        """Require exactly the references a thread turn or a preview carries."""
        thread_fields = (
            "threadId",
            "triggeringMessageId",
            "senderType",
            "context",
            "idempotencyKey",
        )
        if self.voice is not None:
            if self.capability != "tone_preview":
                raise ValueError("voice is only valid on a tone preview")
            if any(getattr(self, name) is not None for name in thread_fields):
                raise ValueError("a tone preview carries voice instead of thread references")
            return self
        if any(getattr(self, name) is None for name in thread_fields):
            raise ValueError(
                "a thread turn requires threadId, triggeringMessageId, senderType, context, "
                "and idempotencyKey"
            )
        return self


class Reply(_ContractModel):
    """A draft shadow reply the Conversation Service persists after the gates pass.

    memoryOutcome reports what the turn did with the owner statement the reply
    answers, and is null when the turn ran no extraction (C-003 revision 4,
    FEAT-002). It defaults to null because a recorded turn drops null members:
    a reply that ran no extraction replays without the member, and null is what
    that reply means.
    """

    body: str = Field(min_length=1, max_length=4000)
    intent: Literal["question", "proposal", "confirmation", "handoff"]
    disclosureLabel: str = Field(min_length=1, max_length=120)
    memoryOutcome: MemoryOutcome | None = None


class MemoryCandidate(_ContractModel):
    """One candidate memory extracted from the triggering message."""

    kind: Literal["preference", "boundary", "relationship", "fact"]
    content: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0, le=1)
    sourceThreadId: str
    sourceMessageId: str


class ActionProposal(_ContractModel):
    """An Action-shaped proposal the runtime never executes.

    ``proposedVersion`` is the immutable plan snapshot the executor records as
    ``Action.versions[0]``; it carries the description, the category parameters,
    and the cost the owner sees (C-003 revision 2).
    """

    category: Literal["messaging", "scheduling", "purchase", "data_share"]
    targetService: Literal["email", "calendar", "stripe", "none"]
    riskLevel: Literal["low", "medium", "high"]
    reversible: bool
    approvalRequired: bool
    proposedVersion: ActionVersion


class ThreadProposal(_ContractModel):
    """The friend thread a conversation turn asks the owner to approve.

    The runtime only proposes: it creates no thread and sends no message. The
    friendship and recipient are one C-005 friend candidate, and the consent is
    what the runtime read when it planned the thread (C-003 revision 9,
    C-005 revision 5, FEAT-004, Screen 8).
    """

    friendshipId: str = Field(min_length=1)
    recipientUserId: str = Field(min_length=1)
    draftBody: str = Field(min_length=1, max_length=4000)
    shadowConsent: ShadowConsent


class Handoff(_ContractModel):
    """A decision to return the conversation to the owner."""

    reason: Literal["low_confidence", "model_refusal", "policy_blocked", "owner_requested"]
    notifyOwner: bool


class VersionStamps(_ContractModel):
    """Reproduction stamps carried on every completed turn.

    ``policyDecisionId`` is absent when the turn context carries none (C-003
    revision 1).
    """

    runtimeVersion: str
    adkVersion: str
    promptVersion: str
    templateVersion: str
    toolSchemaVersion: str
    modelVersion: str
    policyDecisionId: str | None = None


class TurnResult(_ContractModel):
    """One typed result; ``resultType`` selects the populated field."""

    turnId: str = Field(min_length=1)
    resultType: Literal[
        "reply", "memory_candidates", "action_proposal", "thread_proposal", "handoff"
    ]
    reply: Reply | None = None
    memoryCandidates: list[MemoryCandidate] | None = Field(default=None, max_length=20)
    actionProposal: ActionProposal | None = None
    threadProposal: ThreadProposal | None = None
    handoff: Handoff | None = None
    confidence: float = Field(ge=0, le=1)
    versionStamps: VersionStamps

    @model_validator(mode="after")
    def _selected_field_is_populated(self) -> TurnResult:
        """Require the field named by ``resultType`` and no competing field.

        A conversation reply also carries the candidate memories its own
        same-turn extraction produced (FEAT-002), so ``memoryCandidates`` may
        accompany a reply and nothing else may accompany anything. A thread
        proposal carries its friend and draft and nothing else (C-003 revision 9).
        """
        selected = {
            "reply": self.reply,
            "memory_candidates": self.memoryCandidates,
            "action_proposal": self.actionProposal,
            "thread_proposal": self.threadProposal,
            "handoff": self.handoff,
        }
        if selected[self.resultType] is None:
            raise ValueError(f"resultType {self.resultType!r} requires its populated field")
        allowed = {self.resultType}
        if self.resultType == "reply":
            allowed.add("memory_candidates")
        populated = {name for name, value in selected.items() if value is not None}
        if not populated <= allowed:
            raise ValueError("exactly one result field may be populated")
        return self


ProblemCode = Literal[
    "malformed_request",
    "model_unavailable",
    "safety_hold",
    "consent_withdrawn",
    "configuration_error",
    "inactive_thread",
    "dependency_unavailable",
    "rate_limited",
]


class TurnProblem(_ContractModel):
    """RFC 9457 problem details with the internal turn error code."""

    type: str
    title: str
    status: int = Field(ge=100, le=599)
    detail: str
    instance: str | None = None
    correlationId: str
    code: ProblemCode
