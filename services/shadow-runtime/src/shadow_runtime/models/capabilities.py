"""C-004 capability models and the runtime's per-capability response models.

The wire models mirror ``.contracts/internal/C-004-model-gateway-capability.yaml``.
The draft models are what a generation output must parse into before the turn
validates and gates it; they are referenced by the prompt manifest so a prompt
version cannot point at an unknown response shape.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from shadow_runtime.models.entities import (
    ActionCategory,
    ActionTargetService,
    MemoryKind,
    RiskLevel,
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


class ConversationDraft(_WireModel):
    """Structured reply a conversation-generation output must produce (FEAT-004)."""

    body: str = Field(min_length=1, max_length=4000)
    intent: Literal["question", "proposal", "confirmation", "handoff"]
    confidence: float = Field(ge=0, le=1)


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
    """Structured action plan a planning output must produce (FEAT-006)."""

    category: ActionCategory
    targetService: ActionTargetService
    description: str = Field(min_length=1, max_length=500)
    riskLevel: RiskLevel
    reversible: bool
    costCents: int = Field(ge=0)
    confidence: float = Field(ge=0, le=1)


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
