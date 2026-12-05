"""Health probe behavior for the Model Gateway."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_reports_process_state(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "model-gateway",
        "version": "0.0.0",
    }


def test_health_echoes_safe_request_identifiers(client: TestClient) -> None:
    response = client.get(
        "/health",
        headers={"X-Request-ID": "request-1", "X-Correlation-ID": "correlation-1"},
    )

    assert response.headers["x-request-id"] == "request-1"
    assert response.headers["x-correlation-id"] == "correlation-1"


def test_health_replaces_an_unsafe_correlation_identifier(client: TestClient) -> None:
    response = client.get(
        "/health",
        headers={"X-Request-ID": "safe-request", "X-Correlation-ID": "bad value"},
    )

    assert response.headers["x-request-id"] == "safe-request"
    assert response.headers["x-correlation-id"] != "bad value"
    assert response.headers["x-correlation-id"] == response.headers["x-request-id"]
