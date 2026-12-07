"""C-006 boundary conformance for the mounted connector service.

Reads the frozen contract and compares it with the OpenAPI the booted
application publishes, then checks the problem and grant shapes the exercised
routes actually return. No behaviour is re-implemented here; the suite asserts
the boundary the contract declares.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from connector_harness import utc_now_iso

pytestmark = pytest.mark.connector_acceptance

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACT = REPO_ROOT / ".contracts" / "api" / "C-006-connector-service.yaml"
METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}


def contract() -> dict:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


def test_every_contract_operation_is_mounted_with_its_operation_id(stack):
    document = contract()
    published = stack.client.get("/openapi.json").json()

    assert document["x-contract-id"] == "C-006"
    assert document["x-contract-status"].startswith("frozen")

    for path, item in document["paths"].items():
        for method, operation in item.items():
            if method.lower() not in METHODS:
                continue
            assert path in published["paths"], f"{method.upper()} {path} is not mounted"
            mounted = published["paths"][path].get(method.lower())
            assert mounted is not None, f"{method.upper()} {path} is not mounted"
            assert mounted["operationId"] == operation["operationId"], path


def test_a_connector_problem_matches_the_contract_schema(stack):
    document = contract()
    schema = document["components"]["schemas"]["ConnectorProblem"]

    response = stack.client.post(
        "/internal/v1/provider-webhooks/google",
        json={
            "rawBody": '{"kind":"grant_revoked"}',
            "signature": "not-an-oidc-token",
            "contentType": "application/json",
            "receivedAt": utc_now_iso(),
        },
    )

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert set(schema["required"]) <= set(body)
    assert set(body) <= set(schema["properties"])
    assert body["status"] == 401
    assert body["code"] == "invalid_signature"
    assert body["type"].startswith("https://umbra.app/problems/")
    assert body["correlationId"]


def test_a_grant_view_carries_no_token_material(stack, owners):
    owner_id = owners.new()
    connection = stack.connect(owner_id)
    document = contract()
    grant = document["components"]["schemas"]["GrantView"]
    listed = stack.client.get(
        "/internal/v1/connections", params={"userId": owner_id}
    )
    read = stack.client.get(f"/internal/v1/connections/{connection['id']}")

    for response in (listed, read):
        assert response.status_code == 200, response.text
    for view in (listed.json()["items"][0], read.json()):
        assert set(grant["required"]) <= set(view)
        assert set(view) <= set(grant["properties"])
        assert "tokenRef" not in view
        assert "tokenRef" not in response.text
