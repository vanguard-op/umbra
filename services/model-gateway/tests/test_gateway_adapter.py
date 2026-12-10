"""OpenAI-compatible adapter mapping, with no network access."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from model_gateway.adapters.base import ProviderError, ProviderFailure
from model_gateway.adapters.openai_compatible import OpenAICompatibleAdapter
from model_gateway.contract import ContentItem, GenerationParameters
from pydantic import SecretStr


def _items(*texts: str, role: str = "user") -> list[ContentItem]:
    return [ContentItem(role=role, kind="text", text=text) for text in texts]


def _adapter(handler: Any) -> tuple[OpenAICompatibleAdapter, httpx.AsyncClient]:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    adapter = OpenAICompatibleAdapter(
        base_url="https://provider.invalid/",
        api_key=SecretStr("test-key"),
        client=client,
    )
    return adapter, client


async def test_generation_sends_parameters_and_parses_usage() -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["authorization"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": "Hello there."},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 11, "completion_tokens": 4},
            },
        )

    adapter, client = _adapter(handler)
    try:
        result = await adapter.generate(
            model="pin-v1",
            content=[
                ContentItem(role="system", kind="text", text="Answer in one line."),
                ContentItem(role="user", kind="text", text="Say hello."),
            ],
            parameters=GenerationParameters(
                temperature=0.2,
                top_p=0.8,
                seed=3,
                max_output_tokens=50,
            ),
            timeout_seconds=1.0,
        )
    finally:
        await client.aclose()

    assert seen["path"] == "/chat/completions"
    assert seen["authorization"] == "Bearer test-key"
    assert seen["body"]["model"] == "pin-v1"
    assert seen["body"]["messages"] == [
        {"role": "system", "content": "Answer in one line."},
        {"role": "user", "content": "Say hello."},
    ]
    assert seen["body"]["temperature"] == 0.2
    assert seen["body"]["top_p"] == 0.8
    assert seen["body"]["seed"] == 3
    assert seen["body"]["max_tokens"] == 50
    assert seen["body"]["response_format"] == {"type": "json_object"}
    assert result.text == "Hello there."
    assert result.finish_reason == "stop"
    assert result.usage.input_tokens == 11
    assert result.usage.output_tokens == 4


async def test_classification_parses_label_and_score() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["response_format"] == {"type": "json_object"}
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": '{"label": "self_harm", "score": 0.91}'},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 7, "completion_tokens": 2},
            },
        )

    adapter, client = _adapter(handler)
    try:
        result = await adapter.classify(
            model="pin-v1", content=_items("Classify."), timeout_seconds=1.0
        )
    finally:
        await client.aclose()

    assert result.label == "self_harm"
    assert result.score == pytest.approx(0.91)


async def test_classification_rejects_unparseable_content() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "not json"}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 7, "completion_tokens": 2},
            },
        )

    adapter, client = _adapter(handler)
    try:
        with pytest.raises(ProviderError) as failure:
            await adapter.classify(model="pin-v1", content=_items("Classify."), timeout_seconds=1.0)
    finally:
        await client.aclose()

    assert failure.value.failure is ProviderFailure.MALFORMED_OUTPUT


async def test_embedding_parses_the_vector_and_dimensions() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/embeddings"
        return httpx.Response(
            200,
            json={
                "data": [{"embedding": [0.1, 0.2, 0.3]}],
                "usage": {"prompt_tokens": 5},
            },
        )

    adapter, client = _adapter(handler)
    try:
        result = await adapter.embed(model="pin-v1", content=_items("Embed."), timeout_seconds=1.0)
    finally:
        await client.aclose()

    assert result.vector == [0.1, 0.2, 0.3]
    assert result.usage.input_tokens == 5
    assert result.usage.output_tokens == 0


async def test_rate_limit_carries_the_provider_retry_after() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "12"})

    adapter, client = _adapter(handler)
    try:
        with pytest.raises(ProviderError) as failure:
            await adapter.generate(
                model="pin-v1",
                content=_items("Hello."),
                parameters=None,
                timeout_seconds=1.0,
            )
    finally:
        await client.aclose()

    assert failure.value.failure is ProviderFailure.RATE_LIMITED
    assert failure.value.retry_after == 12


async def test_provider_server_error_is_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="provider text that must not leak")

    adapter, client = _adapter(handler)
    try:
        with pytest.raises(ProviderError) as failure:
            await adapter.generate(
                model="pin-v1",
                content=_items("Hello."),
                parameters=None,
                timeout_seconds=1.0,
            )
    finally:
        await client.aclose()

    assert failure.value.failure is ProviderFailure.UNAVAILABLE
    assert "provider text" not in str(failure.value)


async def test_provider_auth_failure_is_configuration() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401)

    adapter, client = _adapter(handler)
    try:
        with pytest.raises(ProviderError) as failure:
            await adapter.generate(
                model="pin-v1",
                content=_items("Hello."),
                parameters=None,
                timeout_seconds=1.0,
            )
    finally:
        await client.aclose()

    assert failure.value.failure is ProviderFailure.CONFIGURATION


async def test_provider_bad_request_is_refused() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400)

    adapter, client = _adapter(handler)
    try:
        with pytest.raises(ProviderError) as failure:
            await adapter.generate(
                model="pin-v1",
                content=_items("Hello."),
                parameters=None,
                timeout_seconds=1.0,
            )
    finally:
        await client.aclose()

    assert failure.value.failure is ProviderFailure.REFUSED


async def test_provider_timeout_is_typed() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    adapter, client = _adapter(handler)
    try:
        with pytest.raises(ProviderError) as failure:
            await adapter.generate(
                model="pin-v1",
                content=_items("Hello."),
                parameters=None,
                timeout_seconds=1.0,
            )
    finally:
        await client.aclose()

    assert failure.value.failure is ProviderFailure.TIMEOUT
    assert failure.value.retryable is True


async def test_a_content_filter_finish_is_a_refusal() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": None}, "finish_reason": "content_filter"}
                ],
                "usage": {"prompt_tokens": 1, "completion_tokens": 0},
            },
        )

    adapter, client = _adapter(handler)
    try:
        with pytest.raises(ProviderError) as failure:
            await adapter.generate(
                model="pin-v1",
                content=_items("Hello."),
                parameters=None,
                timeout_seconds=1.0,
            )
    finally:
        await client.aclose()

    assert failure.value.failure is ProviderFailure.REFUSED


async def test_missing_usage_is_malformed_output() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "Hello."}, "finish_reason": "stop"}
                ]
            },
        )

    adapter, client = _adapter(handler)
    try:
        with pytest.raises(ProviderError) as failure:
            await adapter.generate(
                model="pin-v1",
                content=_items("Hello."),
                parameters=None,
                timeout_seconds=1.0,
            )
    finally:
        await client.aclose()

    assert failure.value.failure is ProviderFailure.MALFORMED_OUTPUT
