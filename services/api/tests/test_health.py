"""Health endpoint behavior: service state, database reachability, build version."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_reports_ok_when_database_answers(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "reachable",
        "version": "test-build",
    }
    assert response.headers["x-request-id"]
    assert response.headers["x-correlation-id"]


def test_health_reports_degraded_when_database_is_unreachable(
    degraded_client: TestClient,
) -> None:
    response = degraded_client.get("/health")

    assert response.status_code == 503
    assert response.json() == {
        "status": "degraded",
        "database": "unreachable",
        "version": "test-build",
    }


def test_safe_request_identifiers_are_propagated(client: TestClient) -> None:
    response = client.get(
        "/health",
        headers={"X-Request-ID": "request-1", "X-Correlation-ID": "correlation-1"},
    )

    assert response.headers["x-request-id"] == "request-1"
    assert response.headers["x-correlation-id"] == "correlation-1"


def test_unsafe_identifiers_are_replaced(client: TestClient) -> None:
    response = client.get(
        "/health",
        headers={"X-Request-ID": "safe-request", "X-Correlation-ID": "bad value"},
    )

    assert response.headers["x-request-id"] == "safe-request"
    assert response.headers["x-correlation-id"] != "bad value"
    assert response.headers["x-correlation-id"] == response.headers["x-request-id"]
