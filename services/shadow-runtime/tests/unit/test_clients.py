"""Typed client behavior against recorded Model Gateway responses (C-004)."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from shadow_runtime.clients import MalformedUpstream, ServiceUnavailable, UpstreamRejected
from shadow_runtime.clients.model_gateway import ModelGatewayClient
from shadow_runtime.models.capabilities import (
    CapabilityRequest,
    GenerationParameters,
    InputReference,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "conversation"


def request() -> CapabilityRequest:
    return CapabilityRequest(
        capability="generation",
        modelVersion="gemini-2.5-pro",
        inputReferences=[InputReference(kind="prompt", id="conversation@v1")],
        parameters=GenerationParameters(temperature=0.4, topP=0.95, seed=7, maxOutputTokens=256),
    )


def client_for(handler) -> ModelGatewayClient:
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return ModelGatewayClient("https://model-gateway.internal", http, 2.0)


async def test_invoke_posts_to_the_c004_path_and_parses_the_response():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=json.loads((FIXTURES / "success.json").read_text()))

    response = await client_for(handler).invoke(request())

    assert seen["path"] == "/internal/v1/capabilities"
    assert seen["body"]["capability"] == "generation"
    assert response.modelVersion == "gemini-2.5-pro-001"
    assert response.output.kind == "generation"


async def test_refusal_maps_to_a_typed_upstream_rejection():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(422, json=json.loads((FIXTURES / "refusal.json").read_text()))

    with pytest.raises(UpstreamRejected) as failure:
        await client_for(handler).invoke(request())

    assert failure.value.code == "refusal"


async def test_server_error_maps_to_service_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"code": "model_unavailable"})

    with pytest.raises(ServiceUnavailable):
        await client_for(handler).invoke(request())


async def test_malformed_body_maps_to_malformed_upstream():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"capability": "generation"})

    with pytest.raises(MalformedUpstream):
        await client_for(handler).invoke(request())
