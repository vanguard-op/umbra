"""Wire models for the frozen C-004 Model Gateway capability boundary.

The models mirror the shapes, enums, and constraints in
``.contracts/api/C-004-model-gateway-capability.yaml`` revision 1. They carry no
behavior beyond the contract's own validations, so a route can return a typed
schema instead of a bare ``dict``.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel


class ContractModel(BaseModel):
    """Base for C-004 models: camelCase wire names, no undeclared fields."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


Capability = Literal["generation", "classification", "embedding"]
ContentRole = Literal["system", "developer", "user", "assistant"]
FinishReason = Literal["stop", "length", "refusal"]
FailureCode = Literal[
    "malformed_request",
    "model_unavailable",
    "timeout",
    "rate_limited",
    "refusal",
    "malformed_output",
    "configuration_error",
]


class ContentItem(ContractModel):
    """One typed input item the caller composed for the pinned provider."""

    role: ContentRole
    kind: Literal["text"]
    text: str = Field(max_length=32_000)


class GenerationParameters(ContractModel):
    """Transport-only generation parameters, ignored by classification and embedding."""

    temperature: float | None = Field(default=None, ge=0, le=2)
    top_p: float | None = Field(default=None, ge=0, le=1)
    seed: int | None = None
    max_output_tokens: int | None = Field(default=None, ge=1)


class CapabilityRequest(ContractModel):
    """One capability invocation against a pinned model version."""

    capability: Capability
    model_version: str = Field(min_length=1)
    input: list[ContentItem] = Field(min_length=1, max_length=64)
    parameters: GenerationParameters | None = None


class GenerationOutput(ContractModel):
    """Generated text returned for the generation capability."""

    kind: Literal["generation"] = "generation"
    text: str
    finish_reason: FinishReason


class ClassificationOutput(ContractModel):
    """Label and score returned for the classification capability."""

    kind: Literal["classification"] = "classification"
    label: str
    score: float = Field(ge=0, le=1)


class EmbeddingOutput(ContractModel):
    """Vector returned for the embedding capability."""

    kind: Literal["embedding"] = "embedding"
    vector: list[float]
    dimensions: int = Field(ge=1)

    @model_validator(mode="after")
    def _dimensions_match_vector(self) -> EmbeddingOutput:
        if self.dimensions != len(self.vector):
            raise ValueError("dimensions must equal the vector length")
        return self


CapabilityOutput = Annotated[
    GenerationOutput | ClassificationOutput | EmbeddingOutput,
    Field(discriminator="kind"),
]


class Usage(ContractModel):
    """Token accounting for one capability call."""

    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)

    @model_validator(mode="after")
    def _total_is_the_sum(self) -> Usage:
        if self.total_tokens != self.input_tokens + self.output_tokens:
            raise ValueError("totalTokens must equal inputTokens plus outputTokens")
        return self


class Cost(ContractModel):
    """Cost metadata for one capability call, in millionths of a US dollar."""

    currency: Literal["USD"] = "USD"
    amount_micros: int = Field(ge=0)


class CapabilityResponse(ContractModel):
    """One typed capability result with usage, cost, and the resolved model version."""

    capability: Capability
    model_version: str
    output: CapabilityOutput
    usage: Usage
    cost: Cost
    latency_ms: int = Field(ge=0)


class ModelProblem(ContractModel):
    """RFC 9457 problem details with the internal model failure class."""

    type: str
    title: str
    status: int = Field(ge=100, le=599)
    detail: str
    instance: str | None = None
    correlation_id: str
    code: FailureCode
