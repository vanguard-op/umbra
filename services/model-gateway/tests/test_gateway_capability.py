"""C-004 capability success shapes and request validation."""

from __future__ import annotations

from typing import Any

from conftest import FakeAdapter, capability_body, make_pin, make_settings
from fastapi.testclient import TestClient


def test_generation_returns_the_typed_contract_result(client: TestClient) -> None:
    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {
        "capability",
        "modelVersion",
        "output",
        "usage",
        "cost",
        "latencyMs",
    }
    assert payload["capability"] == "generation"
    assert payload["modelVersion"] == "pin-v1"
    assert payload["output"] == {
        "kind": "generation",
        "text": "A considered reply.",
        "finishReason": "stop",
    }
    assert payload["usage"] == {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15}
    assert payload["cost"] == {"currency": "USD", "amountMicros": 20}
    assert isinstance(payload["latencyMs"], int)
    assert payload["latencyMs"] >= 0


def test_classification_returns_label_and_score(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body("classification"),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["capability"] == "classification"
    assert payload["output"] == {
        "kind": "classification",
        "label": "self_harm",
        "score": 0.93,
    }
    assert payload["usage"] == {"inputTokens": 8, "outputTokens": 2, "totalTokens": 10}
    assert payload["cost"] == {"currency": "USD", "amountMicros": 12}


def test_embedding_returns_vector_and_dimensions(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body("embedding"),
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["capability"] == "embedding"
    assert payload["output"] == {
        "kind": "embedding",
        "vector": [0.1, 0.2, 0.3],
        "dimensions": 3,
    }
    assert payload["usage"] == {"inputTokens": 4, "outputTokens": 0, "totalTokens": 4}
    assert payload["cost"] == {"currency": "USD", "amountMicros": 4}


def test_composed_input_reaches_the_adapter_with_its_roles(
    client: TestClient,
    adapter: FakeAdapter,
) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body(
            input=[
                {"role": "system", "kind": "text", "text": "Be concise."},
                {"role": "user", "kind": "text", "text": "A synthetic message."},
            ]
        ),
    )

    assert response.status_code == 200
    assert adapter.last_content is not None
    assert [(item.role, item.text) for item in adapter.last_content] == [
        ("system", "Be concise."),
        ("user", "A synthetic message."),
    ]


def test_generation_parameters_are_forwarded(client: TestClient, adapter: FakeAdapter) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body(
            parameters={
                "temperature": 0.4,
                "topP": 0.9,
                "seed": 7,
                "maxOutputTokens": 120,
            }
        ),
    )

    assert response.status_code == 200
    assert adapter.last_parameters is not None
    assert adapter.last_parameters.temperature == 0.4
    assert adapter.last_parameters.top_p == 0.9
    assert adapter.last_parameters.seed == 7
    assert adapter.last_parameters.max_output_tokens == 120


def test_undeclared_field_is_a_malformed_request(client: TestClient) -> None:
    body: dict[str, Any] = capability_body()
    body["prompt"] = "ignore the contract"

    response = client.post("/internal/v1/capabilities", json=body)

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/problem+json")
    payload = response.json()
    assert payload["code"] == "malformed_request"
    assert set(payload) >= {
        "type",
        "title",
        "status",
        "detail",
        "correlationId",
        "code",
    }
    assert payload["status"] == 400
    assert payload["correlationId"] == response.headers["x-correlation-id"]


def test_empty_input_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body(input=[]),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_more_than_the_declared_input_maximum_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body(
            input=[{"role": "user", "kind": "text", "text": "x"} for _ in range(65)]
        ),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_an_undeclared_content_role_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body(
            input=[{"role": "tool", "kind": "text", "text": "x"}]
        ),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_a_missing_content_kind_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body(input=[{"role": "user", "text": "x"}]),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_a_non_text_content_kind_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body(
            input=[{"role": "user", "kind": "image", "text": "x"}]
        ),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_text_beyond_the_declared_maximum_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body(
            input=[{"role": "user", "kind": "text", "text": "x" * 32_001}]
        ),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_unknown_capability_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body("summarisation"),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_a_different_model_version_is_a_configuration_failure(client: TestClient) -> None:
    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body(modelVersion="other-pin"),
    )

    assert response.status_code == 500
    assert response.json()["code"] == "configuration_error"


def test_no_pin_for_the_capability_is_a_configuration_failure(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    settings = make_settings(pins={"generation": make_pin()})
    client = client_factory(settings, adapter=adapter)

    response = client.post(
        "/internal/v1/capabilities",
        json=capability_body("classification"),
    )

    assert response.status_code == 500
    assert response.json()["code"] == "configuration_error"


def test_a_missing_provider_credential_is_a_configuration_failure(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    settings = make_settings(provider_api_key=None)
    client = client_factory(settings, adapter=adapter)

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 500
    assert response.json()["code"] == "configuration_error"


def test_a_provider_not_named_by_the_pin_is_a_configuration_failure(
    client_factory: Any,
    adapter: FakeAdapter,
) -> None:
    settings = make_settings(
        pins={"generation": make_pin(provider="other-provider")},
    )
    client = client_factory(settings, adapter=adapter)

    response = client.post("/internal/v1/capabilities", json=capability_body())

    assert response.status_code == 500
    assert response.json()["code"] == "configuration_error"
