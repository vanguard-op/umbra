"""Failed requests resolve to the RFC 9457 problem envelope both contracts declare."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.main import create_app
from app.settings import Settings


class _ShortMessage(BaseModel):
    message: str = Field(min_length=10)


@pytest.mark.parametrize("path", ["/v1/does-not-exist", "/v1/admin/does-not-exist"])
def test_unknown_contract_route_returns_problem_details(
    client: TestClient,
    path: str,
) -> None:
    response = client.get(path, headers={"X-Correlation-ID": "correlation-abc"})

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert set(body) == {
        "type",
        "title",
        "status",
        "detail",
        "instance",
        "correlationId",
    }
    assert body["type"] == "https://umbra.app/problems/not-found"
    assert body["title"] == "Not Found"
    assert body["status"] == 404
    assert body["instance"] == path
    assert body["correlationId"] == "correlation-abc"
    assert "does-not-exist" not in body["detail"]


def test_unknown_route_generates_a_correlation_id(client: TestClient) -> None:
    response = client.get("/no-such-route")

    body = response.json()
    assert response.status_code == 404
    assert body["correlationId"]
    assert body["correlationId"] == response.headers["x-correlation-id"]


def test_validation_failure_does_not_echo_the_rejected_value(settings: Settings) -> None:
    app = create_app(settings)

    @app.post("/__validate")
    async def validate(payload: _ShortMessage) -> dict[str, str]:
        return {"message": payload.message}

    client = TestClient(app)
    try:
        response = client.post("/__validate", json={"message": "short"})
    finally:
        client.close()

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["type"] == "https://umbra.app/problems/unprocessable-content"
    assert "short" not in response.text


def test_unhandled_exception_returns_a_generic_problem(settings: Settings) -> None:
    app = create_app(settings)

    @app.get("/__boom")
    async def boom() -> None:
        raise RuntimeError("SQL password=umbra-dev and provider text")

    client = TestClient(app, raise_server_exceptions=False)
    try:
        response = client.get("/__boom", headers={"X-Correlation-ID": "correlation-500"})
    finally:
        client.close()

    assert response.status_code == 500
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["type"] == "https://umbra.app/problems/internal-server-error"
    assert body["correlationId"] == "correlation-500"
    assert "umbra-dev" not in response.text
    assert "provider text" not in response.text
