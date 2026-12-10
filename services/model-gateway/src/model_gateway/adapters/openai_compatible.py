"""OpenAI-compatible HTTP adapter for foundation model providers.

The adapter speaks the widely implemented chat-completions and embeddings
shapes. Provider credentials arrive as a ``SecretStr`` and are placed only in the
outbound Authorization header; no error path copies provider text or the key
into a log or a typed failure.
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from typing import Any

import httpx
from pydantic import SecretStr

from model_gateway.adapters.base import (
    ClassificationResult,
    EmbeddingResult,
    GenerationResult,
    ProviderError,
    ProviderFailure,
    ProviderUsage,
)
from model_gateway.contract import ContentItem, FinishReason, GenerationParameters

_FINISH_REASONS: dict[str, FinishReason] = {
    "stop": "stop",
    "length": "length",
    "content_filter": "refusal",
}

_CONFIGURATION_STATUSES = frozenset({401, 403, 404, 405})
_REFUSAL_STATUSES = frozenset({400, 413, 422})


def _messages(content: Sequence[ContentItem]) -> list[dict[str, str]]:
    """Map the caller-composed items onto the provider's message shape."""
    return [{"role": item.role, "content": item.text} for item in content]


def _text(content: Sequence[ContentItem]) -> str:
    """Flatten items for the embeddings endpoint, which takes text, not roles."""
    return "\n".join(item.text for item in content)


def _integer(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _retry_after(headers: httpx.Headers) -> int | None:
    value = headers.get("retry-after")
    if value is None or not value.strip().isdigit():
        return None
    return int(value.strip())


def _usage(body: dict[str, Any]) -> ProviderUsage:
    usage = body.get("usage")
    if not isinstance(usage, dict):
        raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
    input_tokens = _integer(usage.get("prompt_tokens"))
    output_tokens = _integer(usage.get("completion_tokens", 0))
    if input_tokens is None or output_tokens is None:
        raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
    return ProviderUsage(input_tokens=input_tokens, output_tokens=output_tokens)


def _message_content(body: dict[str, Any]) -> tuple[str, FinishReason]:
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
    choice = choices[0]
    if not isinstance(choice, dict):
        raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)

    finish = choice.get("finish_reason")
    message = choice.get("message")
    if not isinstance(message, dict):
        raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)

    text = message.get("content")
    if finish == "content_filter":
        raise ProviderError(ProviderFailure.REFUSED)
    if not isinstance(text, str):
        raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)

    finish_reason = _FINISH_REASONS.get(finish) if isinstance(finish, str) else None
    if finish_reason is None:
        raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
    return text, finish_reason


class OpenAICompatibleAdapter:
    """Provider adapter for the chat-completions and embeddings wire shapes."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: SecretStr,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._client = client
        self._owns_client = client is None

    def _http(self) -> httpx.AsyncClient:
        # The client is created on first use so importing the app or building a
        # tool without a provider configured opens no connection.
        if self._client is None:
            self._client = httpx.AsyncClient()
        return self._client

    async def aclose(self) -> None:
        if self._owns_client and self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _post(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        timeout_seconds: float,
    ) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._api_key.get_secret_value()}"}
        try:
            response = await self._http().post(
                f"{self._base_url}{path}",
                json=payload,
                headers=headers,
                timeout=timeout_seconds,
            )
        except httpx.TimeoutException as exc:
            raise ProviderError(ProviderFailure.TIMEOUT) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(ProviderFailure.UNAVAILABLE) from exc

        self._raise_for_status(response)
        try:
            body = response.json()
        except ValueError as exc:
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT) from exc
        if not isinstance(body, dict):
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
        return body

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        status = response.status_code
        if 200 <= status < 300:
            return
        if status == 429:
            raise ProviderError(
                ProviderFailure.RATE_LIMITED,
                retry_after=_retry_after(response.headers),
            )
        if status in _CONFIGURATION_STATUSES:
            raise ProviderError(ProviderFailure.CONFIGURATION)
        if status >= 500:
            raise ProviderError(ProviderFailure.UNAVAILABLE)
        if status in _REFUSAL_STATUSES:
            raise ProviderError(ProviderFailure.REFUSED)
        # A 3xx or another 4xx is not a shape this adapter can interpret.
        raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)

    async def generate(
        self,
        *,
        model: str,
        content: Sequence[ContentItem],
        parameters: GenerationParameters | None,
        timeout_seconds: float,
    ) -> GenerationResult:
        payload: dict[str, Any] = {
            "model": model,
            "messages": _messages(content),
            # Every generation prompt in this product returns one JSON object;
            # the provider enforces it so a chatty model cannot answer in prose.
            "response_format": {"type": "json_object"},
        }
        if parameters is not None:
            if parameters.temperature is not None:
                payload["temperature"] = parameters.temperature
            if parameters.top_p is not None:
                payload["top_p"] = parameters.top_p
            if parameters.seed is not None:
                payload["seed"] = parameters.seed
            if parameters.max_output_tokens is not None:
                payload["max_tokens"] = parameters.max_output_tokens

        body = await self._post("/chat/completions", payload, timeout_seconds=timeout_seconds)
        text, finish_reason = _message_content(body)
        return GenerationResult(
            text=text,
            finish_reason=finish_reason,
            usage=_usage(body),
        )

    async def classify(
        self,
        *,
        model: str,
        content: Sequence[ContentItem],
        timeout_seconds: float,
    ) -> ClassificationResult:
        payload = {
            "model": model,
            "messages": _messages(content),
            "response_format": {"type": "json_object"},
        }
        body = await self._post("/chat/completions", payload, timeout_seconds=timeout_seconds)
        text, _ = _message_content(body)
        try:
            parsed = json.loads(text)
        except ValueError as exc:
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT) from exc
        if not isinstance(parsed, dict):
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)

        label = parsed.get("label")
        score = parsed.get("score")
        if not isinstance(label, str) or not label.strip():
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
        if isinstance(score, bool) or not isinstance(score, int | float):
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
        score_value = float(score)
        if not math.isfinite(score_value) or not 0 <= score_value <= 1:
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
        return ClassificationResult(
            label=label,
            score=score_value,
            usage=_usage(body),
        )

    async def embed(
        self,
        *,
        model: str,
        content: Sequence[ContentItem],
        timeout_seconds: float,
    ) -> EmbeddingResult:
        payload = {"model": model, "input": _text(content)}
        body = await self._post("/embeddings", payload, timeout_seconds=timeout_seconds)

        data = body.get("data")
        if not isinstance(data, list) or not data:
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
        first = data[0]
        if not isinstance(first, dict):
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
        raw_vector = first.get("embedding")
        if not isinstance(raw_vector, list) or not raw_vector:
            raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)

        vector: list[float] = []
        for value in raw_vector:
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
            number = float(value)
            if not math.isfinite(number):
                raise ProviderError(ProviderFailure.MALFORMED_OUTPUT)
            vector.append(number)

        return EmbeddingResult(vector=vector, usage=_usage(body))
