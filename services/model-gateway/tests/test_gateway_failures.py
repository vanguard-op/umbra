"""C-004 typed failures, bounded retries, rate limiting, and usage records."""

from __future__ import annotations

import logging
from typing import Any

from conftest import (
    FakeAdapter,
    FakeResolver,
    capability_body,
    make_pin,
    make_settings,
)
from fastapi.testclient import TestClient
from model_gateway.adapters.base import ProviderError, ProviderFailure
from model_gateway.resolution import UnconfiguredInputResolver


def _client_for(
    client_factory: Any,
    adapter: FakeAdapter,
    **pin_overrides: Any,
) -> TestClient:
    return client_factory(
        make_settings(pins={"generation": make_pin(**pin_overrides)}),
        adapter=adapter,
        resolver=FakeResolver(),
    )


def test_a_retryable_failure_retries_within_the_configured_bound(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    adapter.failures = [
        ProviderError(ProviderFailure.UNAVAILABLE),
        ProviderError(ProviderFailure.TIMEOUT),
    ]
    client = _client_for(client_factory, adapter, max_retries=2)

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 200
    assert adapter.calls == 3


def test_an_exhausted_retry_bound_returns_the_typed_failure(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    adapter.failures = [ProviderError(ProviderFailure.UNAVAILABLE) for _ in range(3)]
    client = _client_for(client_factory, adapter, max_retries=2)

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 503
    assert response.json()["code"] == "model_unavailable"
    assert adapter.calls == 3


def test_a_terminal_failure_is_not_retried(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    adapter.failures = [ProviderError(ProviderFailure.REFUSED)]
    client = _client_for(client_factory, adapter, max_retries=2)

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 422
    assert response.json()["code"] == "refusal"
    assert adapter.calls == 1


def test_provider_timeout_maps_to_504(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    adapter.failures = [ProviderError(ProviderFailure.TIMEOUT)]
    client = _client_for(client_factory, adapter)

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 504
    assert response.json()["code"] == "timeout"


def test_provider_rate_limit_maps_to_429_with_retry_after(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    adapter.failures = [ProviderError(ProviderFailure.RATE_LIMITED, retry_after=7)]
    client = _client_for(client_factory, adapter)

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 429
    assert response.headers["retry-after"] == "7"
    assert response.json()["code"] == "rate_limited"


def test_provider_malformed_output_maps_to_502(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    adapter.failures = [ProviderError(ProviderFailure.MALFORMED_OUTPUT)]
    client = _client_for(client_factory, adapter)

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 502
    assert response.json()["code"] == "malformed_output"


def test_provider_configuration_failure_maps_to_500(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    adapter.failures = [ProviderError(ProviderFailure.CONFIGURATION)]
    client = _client_for(client_factory, adapter)

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 500
    assert response.json()["code"] == "configuration_error"


def test_the_gateway_rate_limit_returns_429_with_retry_after(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    client = _client_for(client_factory, adapter, requests_per_minute=1)

    first = client.post("/internal/v1/capabilities", json=capability_body())
    second = client.post("/internal/v1/capabilities", json=capability_body())

    assert first.status_code == 200
    assert second.status_code == 429
    assert int(second.headers["retry-after"]) >= 1
    assert second.json()["code"] == "rate_limited"


def test_an_unconfigured_resolver_is_a_configuration_failure(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    client = client_factory(
        make_settings(pins={"generation": make_pin()}),
        adapter=adapter,
        resolver=UnconfiguredInputResolver(),
    )

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 500
    assert response.json()["code"] == "configuration_error"


def test_a_successful_call_records_tokens_cost_and_no_content(
    client: TestClient,
    caplog: Any,
) -> None:
    with caplog.at_level(logging.INFO, logger="model_gateway.usage"):
        response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 200
    records = [record for record in caplog.records if record.name == "model_gateway.usage"]
    assert records
    record = records[-1].__dict__
    assert record["capability"] == "generation"
    assert record["modelVersion"] == "pin-v1"
    assert record["inputTokens"] == 10
    assert record["outputTokens"] == 5
    assert record["totalTokens"] == 15
    assert record["costMicros"] == 20
    assert record["currency"] == "USD"
    assert record["attempts"] == 1
    assert "text" not in record
    assert "vector" not in record
    assert "prompt" not in record
    assert "content" not in record


def test_a_failed_call_records_zero_usage_and_the_typed_code(
    client_factory: Any,
    adapter: FakeAdapter,
    caplog: Any,
) -> None:
    adapter.failures = [ProviderError(ProviderFailure.UNAVAILABLE)]
    client = _client_for(client_factory, adapter)

    with caplog.at_level(logging.WARNING, logger="model_gateway.usage"):
        response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 503
    records = [record for record in caplog.records if record.name == "model_gateway.usage"]
    assert records
    record = records[-1].__dict__
    assert record["outcome"] == "failed"
    assert record["code"] == "model_unavailable"
    assert record["costMicros"] == 0
    assert record["inputTokens"] == 0
    assert "text" not in record
    assert "vector" not in record
