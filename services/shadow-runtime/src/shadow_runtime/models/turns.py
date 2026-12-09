"""C-003 request, result, and problem models.

Field names, required sets, enums, and constraints mirror the frozen contract
``.contracts/internal/C-003-shadow-runtime-turn.yaml``. Transport-only fields are
never written to session state or logs.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from shadow_runtime.models.entities import ActionVersion, SenderType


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


class TurnRequest(_ContractModel):
    """One turn to run through the Shadow Runtime pipeline."""

    capability: Capability
    threadId: str = Field(min_length=1)
    triggeringMessageId: str = Field(min_length=1)
    senderType: SenderType
    context: TurnContext
    idempotencyKey: str = Field(min_length=1, max_length=255)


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
    resultType: Literal["reply", "memory_candidates", "action_proposal", "handoff"]
    reply: Reply | None = None
    memoryCandidates: list[MemoryCandidate] | None = Field(default=None, max_length=20)
    actionProposal: ActionProposal | None = None
    handoff: Handoff | None = None
    confidence: float = Field(ge=0, le=1)
    versionStamps: VersionStamps

    @model_validator(mode="after")
    def _selected_field_is_populated(self) -> TurnResult:
        """Require the field named by ``resultType`` and no competing field.

        A conversation reply also carries the candidate memories its own
        same-turn extraction produced (FEAT-002), so ``memoryCandidates`` may
        accompany a reply and nothing else may accompany anything.
        """
        selected = {
            "reply": self.reply,
            "memory_candidates": self.memoryCandidates,
            "action_proposal": self.actionProposal,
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
