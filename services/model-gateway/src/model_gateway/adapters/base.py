"""Provider adapter port and the typed provider failures it raises.

An adapter is the only place a provider protocol is implemented. It returns
typed results or a ``ProviderError``; it never returns provider text or a raw
status to the capability layer.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from model_gateway.contract import ContentItem, FinishReason, GenerationParameters


class ProviderFailure(StrEnum):
    """Provider failure classes before they map to C-004 codes."""

    TIMEOUT = "timeout"
    UNAVAILABLE = "unavailable"
    RATE_LIMITED = "rate_limited"
    REFUSED = "refused"
    MALFORMED_OUTPUT = "malformed_output"
    CONFIGURATION = "configuration"


_RETRYABLE = frozenset(
    {
        ProviderFailure.TIMEOUT,
        ProviderFailure.UNAVAILABLE,
        ProviderFailure.RATE_LIMITED,
    }
)


class ProviderError(Exception):
    """A provider call failed; the message is a class, never provider text."""

    def __init__(
        self,
        failure: ProviderFailure,
        *,
        retryable: bool | None = None,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(failure.value)
        self.failure = failure
        self.retryable = failure in _RETRYABLE if retryable is None else retryable
        self.retry_after = retry_after


@dataclass(frozen=True, slots=True)
class ProviderUsage:
    """Token counts reported by the provider."""

    input_tokens: int
    output_tokens: int


@dataclass(frozen=True, slots=True)
class GenerationResult:
    """Typed provider result for the generation capability."""

    text: str
    finish_reason: FinishReason
    usage: ProviderUsage


@dataclass(frozen=True, slots=True)
class ClassificationResult:
    """Typed provider result for the classification capability."""

    label: str
    score: float
    usage: ProviderUsage


@dataclass(frozen=True, slots=True)
class EmbeddingResult:
    """Typed provider result for the embedding capability."""

    vector: list[float]
    usage: ProviderUsage


class ProviderAdapter(Protocol):
    """One foundation model provider behind the capability boundary."""

    async def generate(
        self,
        *,
        model: str,
        content: Sequence[ContentItem],
        parameters: GenerationParameters | None,
        timeout_seconds: float,
    ) -> GenerationResult: ...

    async def classify(
        self,
        *,
        model: str,
        content: Sequence[ContentItem],
        timeout_seconds: float,
    ) -> ClassificationResult: ...

    async def embed(
        self,
        *,
        model: str,
        content: Sequence[ContentItem],
        timeout_seconds: float,
    ) -> EmbeddingResult: ...

    async def aclose(self) -> None: ...


class UnconfiguredProviderAdapter:
    """Adapter used until a provider base URL and credential are configured."""

    async def generate(
        self,
        *,
        model: str,
        content: Sequence[ContentItem],
        parameters: GenerationParameters | None,
        timeout_seconds: float,
    ) -> GenerationResult:
        raise ProviderError(ProviderFailure.CONFIGURATION)

    async def classify(
        self,
        *,
        model: str,
        content: Sequence[ContentItem],
        timeout_seconds: float,
    ) -> ClassificationResult:
        raise ProviderError(ProviderFailure.CONFIGURATION)

    async def embed(
        self,
        *,
        model: str,
        content: Sequence[ContentItem],
        timeout_seconds: float,
    ) -> EmbeddingResult:
        raise ProviderError(ProviderFailure.CONFIGURATION)

    async def aclose(self) -> None:
        return None
