"""Shared test configuration for the Model Gateway unit suite."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from pydantic import SecretStr

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from model_gateway.adapters.base import (  # noqa: E402
    ClassificationResult,
    EmbeddingResult,
    GenerationResult,
    ProviderError,
    ProviderUsage,
)
from model_gateway.app import create_app  # noqa: E402
from model_gateway.config import CapabilityPin, Settings  # noqa: E402
from model_gateway.contract import InputReference  # noqa: E402
from model_gateway.resolution import ResolvedInput  # noqa: E402

CAPABILITIES = ("generation", "classification", "embedding")


def make_pin(**overrides: Any) -> CapabilityPin:
    data: dict[str, Any] = {
        "provider": "stub",
        "model_version": "pin-v1",
        "input_micros_per_million_tokens": 1_000_000,
        "output_micros_per_million_tokens": 2_000_000,
        "requests_per_minute": 1_000,
        "timeout_seconds": 1.0,
        "max_retries": 0,
        "retry_backoff_seconds": 0.0,
    }
    data.update(overrides)
    return CapabilityPin(**data)


def make_settings(*, pins: dict[str, CapabilityPin] | None = None, **overrides: Any) -> Settings:
    data: dict[str, Any] = {
        "provider_name": "stub",
        "provider_base_url": "https://provider.invalid",
        "provider_api_key": SecretStr("test-key"),
        "capability_pins": pins or {capability: make_pin() for capability in CAPABILITIES},
    }
    data.update(overrides)
    return Settings(_env_file=None, **data)


class FakeAdapter:
    """Adapter double that records the call and replays scripted failures."""

    def __init__(self) -> None:
        self.calls = 0
        self.failures: list[ProviderError] = []
        self.generation = GenerationResult(
            text="A considered reply.",
            finish_reason="stop",
            usage=ProviderUsage(input_tokens=10, output_tokens=5),
        )
        self.classification = ClassificationResult(
            label="self_harm",
            score=0.93,
            usage=ProviderUsage(input_tokens=8, output_tokens=2),
        )
        self.embedding = EmbeddingResult(
            vector=[0.1, 0.2, 0.3],
            usage=ProviderUsage(input_tokens=4, output_tokens=0),
        )
        self.last_content: str | None = None
        self.last_parameters: Any = None
        self.closed = False

    def _count(self) -> None:
        self.calls += 1
        if self.failures:
            raise self.failures.pop(0)

    async def generate(
        self,
        *,
        model: str,
        content: str,
        parameters: Any,
        timeout_seconds: float,
    ) -> GenerationResult:
        self._count()
        self.last_content = content
        self.last_parameters = parameters
        return self.generation

    async def classify(
        self,
        *,
        model: str,
        content: str,
        timeout_seconds: float,
    ) -> ClassificationResult:
        self._count()
        self.last_content = content
        return self.classification

    async def embed(
        self,
        *,
        model: str,
        content: str,
        timeout_seconds: float,
    ) -> EmbeddingResult:
        self._count()
        self.last_content = content
        return self.embedding

    async def aclose(self) -> None:
        self.closed = True


class FakeResolver:
    """Resolver double that returns one synthetic segment."""

    def __init__(self, text: str = "A synthetic input statement.") -> None:
        self.text = text
        self.references: list[InputReference] = []

    async def resolve(self, references: Any, /) -> ResolvedInput:
        self.references = list(references)
        return ResolvedInput(text=self.text)


@pytest.fixture
def adapter() -> FakeAdapter:
    return FakeAdapter()


@pytest.fixture
def resolver() -> FakeResolver:
    return FakeResolver()


@pytest.fixture
def client_factory() -> Iterator[Any]:
    clients: list[TestClient] = []

    def build(
        settings: Settings | None = None,
        *,
        adapter: FakeAdapter | None = None,
        resolver: FakeResolver | None = None,
    ) -> TestClient:
        app = create_app(
            settings or make_settings(),
            adapter=adapter or FakeAdapter(),
            resolver=resolver or FakeResolver(),
        )
        test_client = TestClient(app)
        clients.append(test_client)
        return test_client

    yield build
    for test_client in clients:
        test_client.close()


@pytest.fixture
def client(client_factory: Any, adapter: FakeAdapter, resolver: FakeResolver) -> TestClient:
    return client_factory(adapter=adapter, resolver=resolver)


def capability_body(capability: str = "generation", **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "capability": capability,
        "modelVersion": "pin-v1",
        "inputReferences": [{"kind": "message", "id": "message-1"}],
    }
    payload.update(overrides)
    return payload
