"""Capability routing, bounded retries, rate limiting, and usage accounting.

The service resolves the pinned model, invokes the provider adapter, and builds
the typed C-004 result. Every success and failure writes one usage record with
the capability, model version, token counts, cost, latency, attempts, and typed
code; prompt text, message content, and vectors are never recorded
(NFR-022, NFR-023, NFR-025).
"""

from __future__ import annotations

import asyncio
import logging
import math
import time
from collections import defaultdict, deque
from collections.abc import Callable

from pydantic import ValidationError

from model_gateway.adapters.base import (
    ClassificationResult,
    EmbeddingResult,
    GenerationResult,
    ProviderAdapter,
    ProviderError,
    ProviderFailure,
    ProviderUsage,
)
from model_gateway.config import CapabilityPin, Settings
from model_gateway.contract import (
    CapabilityRequest,
    CapabilityResponse,
    ClassificationOutput,
    Cost,
    EmbeddingOutput,
    GenerationOutput,
    Usage,
)
from model_gateway.errors import GatewayError
from model_gateway.resolution import InputResolver, ResolvedInput

usage_logger = logging.getLogger("model_gateway.usage")

_RATE_WINDOW_SECONDS = 60.0


class SlidingWindowRateLimiter:
    """Per-capability request limiter over a rolling one-minute window."""

    def __init__(
        self,
        *,
        window_seconds: float = _RATE_WINDOW_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._window_seconds = window_seconds
        self._clock = clock
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def retry_after(self, key: str, limit: int) -> int | None:
        """Record one request; return seconds to wait when the limit is reached."""
        now = self._clock()
        bucket = self._buckets[key]
        cutoff = now - self._window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            return max(1, math.ceil(bucket[0] + self._window_seconds - now))
        bucket.append(now)
        return None


def _micros(tokens: int, micros_per_million_tokens: int) -> int:
    numerator = tokens * micros_per_million_tokens
    return (numerator + 500_000) // 1_000_000


def _cost(pin: CapabilityPin, usage: Usage) -> Cost:
    amount = _micros(usage.input_tokens, pin.input_micros_per_million_tokens) + _micros(
        usage.output_tokens, pin.output_micros_per_million_tokens
    )
    return Cost(currency="USD", amount_micros=amount)


def _elapsed_ms(started: float) -> int:
    return max(0, round((time.perf_counter() - started) * 1000))


def _gateway_error(failure: ProviderError) -> GatewayError:
    if failure.failure is ProviderFailure.TIMEOUT:
        return GatewayError.timeout()
    if failure.failure is ProviderFailure.UNAVAILABLE:
        return GatewayError.unavailable()
    if failure.failure is ProviderFailure.RATE_LIMITED:
        return GatewayError.rate_limited(
            failure.retry_after if failure.retry_after is not None else 1
        )
    if failure.failure is ProviderFailure.REFUSED:
        return GatewayError.refusal()
    if failure.failure is ProviderFailure.MALFORMED_OUTPUT:
        return GatewayError.malformed_output()
    return GatewayError.configuration("The provider rejected the configured credentials or model.")


class CapabilityService:
    """One pinned-model interface for generation, classification, and embeddings."""

    def __init__(
        self,
        *,
        settings: Settings,
        adapter: ProviderAdapter,
        resolver: InputResolver,
        logger: logging.Logger = usage_logger,
        limiter: SlidingWindowRateLimiter | None = None,
    ) -> None:
        self._settings = settings
        self._adapter = adapter
        self._resolver = resolver
        self._logger = logger
        self._limiter = limiter or SlidingWindowRateLimiter()

    async def aclose(self) -> None:
        await self._adapter.aclose()

    async def invoke(self, request: CapabilityRequest) -> CapabilityResponse:
        """Route one capability call and return its typed result or a typed failure."""
        started = time.perf_counter()
        attempts = 0
        pin: CapabilityPin | None = None
        try:
            pin = self._pin_for(request)
            self._require_provider(pin)

            retry_after = self._limiter.retry_after(request.capability, pin.requests_per_minute)
            if retry_after is not None:
                raise GatewayError.rate_limited(retry_after)

            resolved = await self._resolve(request)
            while True:
                attempts += 1
                try:
                    output, provider_usage = await self._call(request, pin, resolved)
                    break
                except ProviderError as failure:
                    if failure.retryable and attempts <= pin.max_retries:
                        delay = pin.retry_backoff_seconds * (2 ** (attempts - 1))
                        if failure.retry_after is not None:
                            delay = max(delay, float(failure.retry_after))
                        await asyncio.sleep(delay)
                        continue
                    raise _gateway_error(failure) from failure
            try:
                usage = Usage(
                    input_tokens=provider_usage.input_tokens,
                    output_tokens=provider_usage.output_tokens,
                    total_tokens=provider_usage.input_tokens + provider_usage.output_tokens,
                )
            except ValidationError as exc:
                raise GatewayError.malformed_output() from exc

            cost = _cost(pin, usage)
            latency_ms = _elapsed_ms(started)
            response = CapabilityResponse(
                capability=request.capability,
                model_version=pin.model_version,
                output=output,
                usage=usage,
                cost=cost,
                latency_ms=latency_ms,
            )
        except GatewayError as error:
            self._record_failure(request, pin, error, attempts, _elapsed_ms(started))
            raise

        self._record_success(request, pin, response, attempts)
        return response

    async def _call(
        self,
        request: CapabilityRequest,
        pin: CapabilityPin,
        resolved: ResolvedInput,
    ) -> tuple[GenerationOutput | ClassificationOutput | EmbeddingOutput, ProviderUsage]:
        try:
            if request.capability == "generation":
                result: GenerationResult = await self._adapter.generate(
                    model=pin.model_version,
                    content=resolved.text,
                    parameters=request.parameters,
                    timeout_seconds=pin.timeout_seconds,
                )
                return (
                    GenerationOutput(
                        kind="generation",
                        text=result.text,
                        finish_reason=result.finish_reason,
                    ),
                    result.usage,
                )

            if request.capability == "classification":
                classified: ClassificationResult = await self._adapter.classify(
                    model=pin.model_version,
                    content=resolved.text,
                    timeout_seconds=pin.timeout_seconds,
                )
                return (
                    ClassificationOutput(
                        kind="classification",
                        label=classified.label,
                        score=classified.score,
                    ),
                    classified.usage,
                )

            embedded: EmbeddingResult = await self._adapter.embed(
                model=pin.model_version,
                content=resolved.text,
                timeout_seconds=pin.timeout_seconds,
            )
            return (
                EmbeddingOutput(
                    kind="embedding",
                    vector=embedded.vector,
                    dimensions=len(embedded.vector),
                ),
                embedded.usage,
            )
        except ValidationError as exc:
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT) from exc

    async def _resolve(self, request: CapabilityRequest) -> ResolvedInput:
        try:
            resolved = await self._resolver.resolve(request.input_references)
        except GatewayError:
            raise
        except Exception as exc:
            raise GatewayError.configuration(
                "The input references could not be resolved."
            ) from exc
        if not isinstance(resolved, ResolvedInput) or not resolved.text.strip():
            raise GatewayError.configuration("The input references resolved to no content.")
        return resolved

    def _pin_for(self, request: CapabilityRequest) -> CapabilityPin:
        pin = self._settings.capability_pins.get(request.capability)
        if pin is None:
            raise GatewayError.configuration(
                f"No model pin is configured for the {request.capability} capability."
            )
        if pin.model_version != request.model_version:
            raise GatewayError.configuration(
                f"The requested model version does not match the {request.capability} pin."
            )
        return pin

    def _require_provider(self, pin: CapabilityPin) -> None:
        settings = self._settings
        if (
            settings.provider_name is None
            or settings.provider_base_url is None
            or settings.provider_api_key is None
            or not settings.provider_api_key.get_secret_value()
        ):
            raise GatewayError.configuration(
                "The provider credential or base URL is not configured."
            )
        if pin.provider != settings.provider_name:
            raise GatewayError.configuration(
                f"The {pin.provider} provider named by the capability pin is not configured."
            )

    def _record_success(
        self,
        request: CapabilityRequest,
        pin: CapabilityPin,
        response: CapabilityResponse,
        attempts: int,
    ) -> None:
        self._logger.info(
            "model call completed",
            extra={
                "capability": request.capability,
                "modelVersion": pin.model_version,
                "provider": pin.provider,
                "outcome": "ok",
                "inputTokens": response.usage.input_tokens,
                "outputTokens": response.usage.output_tokens,
                "totalTokens": response.usage.total_tokens,
                "costMicros": response.cost.amount_micros,
                "currency": response.cost.currency,
                "latencyMs": response.latency_ms,
                "attempts": attempts,
            },
        )

    def _record_failure(
        self,
        request: CapabilityRequest,
        pin: CapabilityPin | None,
        error: GatewayError,
        attempts: int,
        latency_ms: int,
    ) -> None:
        fields: dict[str, object] = {
            "capability": request.capability,
            "modelVersion": pin.model_version if pin is not None else request.model_version,
            "outcome": "failed",
            "inputTokens": 0,
            "outputTokens": 0,
            "totalTokens": 0,
            "costMicros": 0,
            "currency": "USD",
            "latencyMs": latency_ms,
            "attempts": attempts,
            "code": error.code.value,
        }
        provider = pin.provider if pin is not None else self._settings.provider_name
        if provider is not None:
            fields["provider"] = provider
        self._logger.warning("model call failed", extra=fields)
