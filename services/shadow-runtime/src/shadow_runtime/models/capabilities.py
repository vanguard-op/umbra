"""C-004 capability models and the runtime's per-capability response models.

The wire models mirror ``.contracts/internal/C-004-model-gateway-capability.yaml``.
The draft models are what a generation output must parse into before the turn
validates and gates it; they are referenced by the prompt manifest so a prompt
version cannot point at an unknown response shape.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from shadow_runtime.models.entities import (
    ActionCategory,
    ActionParameters,
    ActionTargetService,
    DataShareParameters,
    MemoryKind,
    MessagingParameters,
    PurchaseParameters,
    RiskLevel,
    SchedulingParameters,
)


class _WireModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ModelCapability(StrEnum):
    """Capability name the Model Gateway accepts (C-004)."""

    GENERATION = "generation"
    CLASSIFICATION = "classification"
    EMBEDDING = "embedding"


class ContentRole(StrEnum):
    """Conversation role the caller assigns to one composed input item (C-004)."""

    SYSTEM = "system"
    DEVELOPER = "developer"
    USER = "user"
    ASSISTANT = "assistant"


class ContentItem(_WireModel):
    """One typed input item the caller composed; never logged or telemetered."""

    role: ContentRole
    kind: Literal["text"]
    text: str = Field(max_length=32000)


class GenerationParameters(_WireModel):
    """Transport-only generation parameters."""

    temperature: float = Field(ge=0, le=2)
    topP: float = Field(ge=0, le=1)
    seed: int
    maxOutputTokens: int = Field(ge=1)


class CapabilityRequest(_WireModel):
    """One capability invocation against a pinned model version."""

    capability: ModelCapability
    modelVersion: str = Field(min_length=1)
    input: list[ContentItem] = Field(min_length=1, max_length=64)
    parameters: GenerationParameters | None = None


class Usage(_WireModel):
    """Token accounting for one capability call."""

    inputTokens: int = Field(ge=0)
    outputTokens: int = Field(ge=0)
    totalTokens: int = Field(ge=0)


class Cost(_WireModel):
    """Cost metadata for one capability call."""

    currency: Literal["USD"]
    amountMicros: int = Field(ge=0)


class GenerationOutput(_WireModel):
    """Generated text returned for the generation capability."""

    kind: Literal["generation"]
    text: str
    finishReason: Literal["stop", "length", "refusal"]


class ClassificationOutput(_WireModel):
    """Label and score returned for the classification capability."""

    kind: Literal["classification"]
    label: str
    score: float = Field(ge=0, le=1)


class EmbeddingOutput(_WireModel):
    """Vector returned for the embedding capability."""

    kind: Literal["embedding"]
    vector: list[float]
    dimensions: int = Field(ge=1)


CapabilityOutput = Annotated[
    GenerationOutput | ClassificationOutput | EmbeddingOutput,
    Field(discriminator="kind"),
]


class CapabilityResponse(_WireModel):
    """One typed capability result with usage, cost, and the resolved model version."""

    capability: ModelCapability
    modelVersion: str
    output: CapabilityOutput
    usage: Usage
    cost: Cost
    latencyMs: int = Field(ge=0)


class ModelProblem(_WireModel):
    """RFC 9457 problem details from the Model Gateway."""

    type: str
    title: str
    status: int = Field(ge=100, le=599)
    detail: str
    instance: str | None = None
    correlationId: str
    code: Literal[
        "malformed_request",
        "model_unavailable",
        "timeout",
        "rate_limited",
        "refusal",
        "malformed_output",
        "configuration_error",
    ]


# --- Runtime response models -------------------------------------------------
# These are the shapes an active prompt advertises in prompts/manifest.json.


class ThreadProposalDraft(_WireModel):
    """The friend thread a conversation generation asks the owner to approve.

    The model selects one friend the C-005 thread context listed and writes the
    opening message; the runtime supplies the friendship and the consent state it
    read, so the model never invents either (C-003 revision 9, C-005 revision 5).
    """

    recipientUserId: str = Field(min_length=1)
    draftBody: str = Field(min_length=1, max_length=4000)


class ConversationDraft(_WireModel):
    """Structured output of a conversation-generation turn (FEAT-004).

    An answer alone carries the reply body; a thread proposal carries the named
    friend and the draft opening message instead, and no body. Exactly one of the
    two shapes is populated (C-003 revision 9, Screen 8, Flow 12).
    """

    body: str | None = Field(default=None, min_length=1, max_length=4000)
    intent: Literal["question", "proposal", "confirmation", "handoff"]
    confidence: float = Field(ge=0, le=1)
    threadProposal: ThreadProposalDraft | None = None

    @model_validator(mode="after")
    def _one_conversation_result(self) -> ConversationDraft:
        """Require a reply body or a thread proposal, never both."""
        if self.threadProposal is not None:
            if self.intent != "proposal":
                raise ValueError("a thread proposal carries the proposal intent")
            if self.body is not None:
                raise ValueError("a thread proposal carries a draft instead of a reply body")
        elif self.body is None:
            raise ValueError("a reply carries its body")
        return self


class ExtractedMemoryDraft(_WireModel):
    """One candidate memory from an extraction output (FEAT-002)."""

    kind: MemoryKind
    content: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0, le=1)
    sourceMessageId: str = Field(min_length=1)


class MemoryExtractionDraft(_WireModel):
    """Structured output of a memory-extraction turn (FEAT-002)."""

    memories: list[ExtractedMemoryDraft] = Field(default_factory=list, max_length=20)


class ActionPlanDraft(_WireModel):
    """Structured action plan a planning output must produce (FEAT-006).

    The plan carries the parameters its category needs, so the executor never
    receives a purchase without a merchant and amount or a message without a
    recipient. A purchase names Stripe and its amount must equal the cost shown
    to the owner; one turn plans one purchase, never a split (FEAT-006).
    """

    category: ActionCategory
    targetService: ActionTargetService
    description: str = Field(min_length=1, max_length=500)
    parameters: ActionParameters
    riskLevel: RiskLevel
    reversible: bool
    costCents: int = Field(ge=0)
    confidence: float = Field(ge=0, le=1)

    @model_validator(mode="before")
    @classmethod
    def _one_plan_per_turn(cls, value: object) -> object:
        """Refuse a batch of plans; a split purchase is one purchase, not several."""
        if isinstance(value, list):
            raise ValueError("action planning returns one plan, never a split purchase")
        return value

    @model_validator(mode="after")
    def _parameters_match_the_category(self) -> ActionPlanDraft:
        """Pair each category with its parameter shape and target service."""
        if self.category == "messaging":
            if not isinstance(self.parameters, MessagingParameters):
                raise ValueError("a messaging plan carries recipient, subject, and body")
            if self.targetService != "email":
                raise ValueError("a messaging plan targets the owner's email account")
        elif self.category == "scheduling":
            if not isinstance(self.parameters, SchedulingParameters):
                raise ValueError("a scheduling plan carries the event details")
            if self.targetService != "calendar":
                raise ValueError("a scheduling plan targets the owner's calendar")
        elif self.category == "purchase":
            if not isinstance(self.parameters, PurchaseParameters):
                raise ValueError("a purchase plan carries merchant, amountCents, and currency")
            if self.targetService != "stripe":
                raise ValueError("a purchase is paid through Stripe")
            if self.costCents != self.parameters.amountCents:
                raise ValueError("a purchase cost equals its amountCents")
        else:
            if not isinstance(self.parameters, DataShareParameters):
                raise ValueError("a data share plan carries recipient, data, and purpose")
            # A data share uses email, calendar, or no connected service; Stripe
            # is the purchase rail only (FEAT-006).
            if self.targetService == "stripe":
                raise ValueError("a data share does not target Stripe")
        return self


class ToneDraft(_WireModel):
    """Structured tone preview returned for a tone-preview capability (FEAT-013)."""

    body: str = Field(min_length=1, max_length=4000)
    confidence: float = Field(ge=0, le=1)


RESPONSE_MODELS: dict[str, type[BaseModel]] = {
    "ConversationDraft": ConversationDraft,
    "MemoryExtractionDraft": MemoryExtractionDraft,
    "ActionPlanDraft": ActionPlanDraft,
    "ToneDraft": ToneDraft,
}
