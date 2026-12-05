"""C-004 embedding client shape and failure mapping."""

from __future__ import annotations

import json

import httpx
import pytest

from app.memory.embeddings import EmbeddingUnavailable, ModelGatewayEmbeddingClient


def _client(
    handler, *, base_url: str | None = "https://gateway.test"
) -> ModelGatewayEmbeddingClient:
    return ModelGatewayEmbeddingClient(
        base_url=base_url,
        model_version="embedding-2026-01",
        timeout_seconds=1.0,
        transport=httpx.MockTransport(handler),
    )


def _success(vector: list[float]) -> dict:
    return {
        "capability": "embedding",
        "modelVersion": "embedding-2026-01",
        "output": {
            "kind": "embedding",
            "vector": vector,
            "dimensions": len(vector),
        },
        "usage": {"inputTokens": 4, "outputTokens": 0, "totalTokens": 4},
        "cost": {"currency": "USD", "amountMicros": 1},
        "latencyMs": 12,
    }


async def test_embedding_request_matches_the_c004_shape() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json=_success([0.25, -0.5]))

    vector = await _client(handler).embed("I prefer morning meetings.")

    assert vector == [0.25, -0.5]
    assert captured["url"] == "https://gateway.test/internal/v1/capabilities"
    body = captured["body"]
    assert body["capability"] == "embedding"
    assert body["modelVersion"] == "embedding-2026-01"
    assert body["input"] == [{"role": "user", "kind": "text", "text": "I prefer morning meetings."}]


async def test_a_typed_gateway_failure_becomes_unavailable() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            503,
            json={
                "type": "https://umbra.app/problems/model-unavailable",
                "title": "Model Unavailable",
                "status": 503,
                "detail": "The pinned model is unavailable.",
                "correlationId": "corr",
                "code": "model_unavailable",
            },
        )

    with pytest.raises(EmbeddingUnavailable):
        await _client(handler).embed("I prefer morning meetings.")


async def test_a_malformed_output_becomes_unavailable() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "capability": "embedding",
                "modelVersion": "embedding-2026-01",
                "output": {"kind": "embedding", "vector": [0.1], "dimensions": 2},
                "usage": {"inputTokens": 1, "outputTokens": 0, "totalTokens": 1},
                "cost": {"currency": "USD", "amountMicros": 1},
                "latencyMs": 1,
            },
        )

    with pytest.raises(EmbeddingUnavailable):
        await _client(handler).embed("I prefer morning meetings.")


async def test_an_unconfigured_client_is_unavailable() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:  # pragma: no cover
        raise AssertionError("an unconfigured client must not call the network")

    with pytest.raises(EmbeddingUnavailable):
        await _client(handler, base_url=None).embed("I prefer morning meetings.")
