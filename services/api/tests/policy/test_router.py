"""C-001 route conformance for the policy surface."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.gateway.dependencies import get_redis
from app.gateway.idempotency import IdempotencyStore
from app.gateway.principal import Principal, SessionStore, get_current_principal
from app.main import create_app
from app.persistence.models.enums import UserRole
from app.policy.router import get_policy_service
from app.policy.service import PolicyService
from app.settings import Settings
from tests.policy.helpers import NOW, InMemoryPolicyStore

PRINCIPAL = Principal(
    userId="user-1",
    sessionId="session-1",
    role=UserRole.USER,
    secondFactor=False,
    expiresAt=datetime(2099, 1, 1, tzinfo=UTC),
)


def _build_client(
    settings: Settings,
    fake_redis,
    store: InMemoryPolicyStore,
    *,
    authenticated: bool = True,
) -> TestClient:
    app = create_app(settings)
    app.state.redis = fake_redis
    app.state.sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    app.state.idempotency = IdempotencyStore(fake_redis, settings.idempotency_ttl_seconds)
    service = PolicyService(store, clock=lambda: NOW)
    app.dependency_overrides[get_redis] = lambda: fake_redis
    app.dependency_overrides[get_policy_service] = lambda: service
    if authenticated:
        app.dependency_overrides[get_current_principal] = lambda: PRINCIPAL
    return TestClient(app)


@pytest.fixture
def policy_client(
    settings: Settings,
    fake_redis,
    store: InMemoryPolicyStore,
) -> Iterator[TestClient]:
    client = _build_client(settings, fake_redis, store)
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def anonymous_client(
    settings: Settings,
    fake_redis,
    store: InMemoryPolicyStore,
) -> Iterator[TestClient]:
    client = _build_client(settings, fake_redis, store, authenticated=False)
    try:
        yield client
    finally:
        client.close()


def test_an_anonymous_caller_is_rejected_before_the_service(
    anonymous_client: TestClient,
) -> None:
    response = anonymous_client.get("/v1/policy-rules")

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")


def test_create_list_read_and_delete(policy_client: TestClient) -> None:
    created = policy_client.post(
        "/v1/policy-rules",
        json={
            "scopeType": "global",
            "actionCategory": "messaging",
            "decision": "allow",
        },
    )
    assert created.status_code == 201
    body = created.json()
    rule_id = body["id"]
    assert body["userId"] == "user-1"
    assert body["scopeType"] == "global"
    assert body["actionCategory"] == "messaging"
    assert body["decision"] == "allow"

    listed = policy_client.get("/v1/policy-rules")
    assert listed.status_code == 200
    assert listed.json()["nextCursor"] is None
    assert [item["id"] for item in listed.json()["items"]] == [rule_id]

    read = policy_client.get(f"/v1/policy-rules/{rule_id}")
    assert read.status_code == 200
    assert read.json()["id"] == rule_id

    deleted = policy_client.delete(f"/v1/policy-rules/{rule_id}")
    assert deleted.status_code == 204
    assert deleted.content == b""

    missing = policy_client.get(f"/v1/policy-rules/{rule_id}")
    assert missing.status_code == 404


def test_list_filters_by_scope_and_category(policy_client: TestClient) -> None:
    for scope, category in (
        ("global", "messaging"),
        ("category", "purchases"),
        ("group", "scheduling"),
    ):
        payload = {
            "scopeType": scope,
            "actionCategory": category,
            "decision": "allow",
        }
        if scope == "group":
            payload["scopeId"] = "group-1"
        assert policy_client.post("/v1/policy-rules", json=payload).status_code == 201

    filtered = policy_client.get(
        "/v1/policy-rules",
        params={"actionCategory": "purchases"},
    )
    scoped = policy_client.get(
        "/v1/policy-rules",
        params={"scopeType": "group"},
    )

    assert [item["actionCategory"] for item in filtered.json()["items"]] == ["purchases"]
    assert [item["scopeType"] for item in scoped.json()["items"]] == ["group"]


def test_patch_updates_the_rule(policy_client: TestClient) -> None:
    rule_id = policy_client.post(
        "/v1/policy-rules",
        json={
            "scopeType": "category",
            "actionCategory": "purchases",
            "decision": "ask",
        },
    ).json()["id"]

    updated = policy_client.patch(
        f"/v1/policy-rules/{rule_id}",
        json={"decision": "allow", "spendLimitCents": 5000},
    )

    assert updated.status_code == 200
    assert updated.json()["decision"] == "allow"
    assert updated.json()["spendLimitCents"] == 5000


def test_patch_can_clear_the_spend_limit_and_omitting_preserves_it(
    policy_client: TestClient,
) -> None:
    """C-001 revision 9: null clears the ceiling and a cleared rule omits the property."""
    rule_id = policy_client.post(
        "/v1/policy-rules",
        json={
            "scopeType": "category",
            "actionCategory": "purchases",
            "decision": "allow",
            "spendLimitCents": 5000,
        },
    ).json()["id"]

    preserved = policy_client.patch(
        f"/v1/policy-rules/{rule_id}",
        json={"decision": "ask"},
    )
    cleared = policy_client.patch(
        f"/v1/policy-rules/{rule_id}",
        json={"spendLimitCents": None},
    )
    read = policy_client.get(f"/v1/policy-rules/{rule_id}")

    assert preserved.status_code == 200
    assert preserved.json()["spendLimitCents"] == 5000
    assert cleared.status_code == 200
    assert "spendLimitCents" not in cleared.json()
    assert "spendLimitCents" not in read.json()


def test_duplicate_scope_and_category_is_a_conflict(policy_client: TestClient) -> None:
    payload = {
        "scopeType": "global",
        "actionCategory": "data_sharing",
        "decision": "block",
    }
    assert policy_client.post("/v1/policy-rules", json=payload).status_code == 201

    response = policy_client.post("/v1/policy-rules", json=payload)

    assert response.status_code == 409
    assert response.json()["status"] == 409


def test_a_scoped_rule_without_an_id_is_unprocessable(policy_client: TestClient) -> None:
    response = policy_client.post(
        "/v1/policy-rules",
        json={
            "scopeType": "group",
            "actionCategory": "messaging",
            "decision": "allow",
        },
    )

    assert response.status_code == 422
    assert response.json()["status"] == 422


def test_quiet_hours_accept_an_overnight_window(policy_client: TestClient) -> None:
    response = policy_client.post(
        "/v1/policy-rules",
        json={
            "scopeType": "global",
            "actionCategory": "messaging",
            "decision": "allow",
            "quietStart": "22:00",
            "quietEnd": "07:00",
        },
    )

    assert response.status_code == 201
    assert response.json()["quietStart"] == "22:00"
    assert response.json()["quietEnd"] == "07:00"


def test_quiet_hours_accept_equal_bounds_as_no_window(policy_client: TestClient) -> None:
    response = policy_client.post(
        "/v1/policy-rules",
        json={
            "scopeType": "global",
            "actionCategory": "messaging",
            "decision": "allow",
            "quietStart": "22:00",
            "quietEnd": "22:00",
        },
    )

    assert response.status_code == 201
    assert response.json()["quietStart"] == response.json()["quietEnd"] == "22:00"


def test_malformed_quiet_hours_remain_unprocessable(policy_client: TestClient) -> None:
    response = policy_client.post(
        "/v1/policy-rules",
        json={
            "scopeType": "global",
            "actionCategory": "messaging",
            "decision": "allow",
            "quietStart": "25:00",
            "quietEnd": "07:00",
        },
    )

    assert response.status_code == 422


def test_unknown_fields_are_rejected(policy_client: TestClient) -> None:
    response = policy_client.post(
        "/v1/policy-rules",
        json={
            "scopeType": "global",
            "actionCategory": "messaging",
            "decision": "allow",
            "ruleText": "never send anything",
        },
    )

    assert response.status_code == 422
    assert "never send anything" not in response.text


def test_invalid_paging_input_is_rejected(policy_client: TestClient) -> None:
    invalid_cursor = policy_client.get("/v1/policy-rules", params={"cursor": "junk"})
    oversized_page = policy_client.get("/v1/policy-rules", params={"limit": 101})

    assert invalid_cursor.status_code == 400
    assert oversized_page.status_code == 422


def test_a_missing_rule_is_a_problem_document(policy_client: TestClient) -> None:
    response = policy_client.patch(
        "/v1/policy-rules/does-not-exist",
        json={"decision": "block"},
    )

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["correlationId"]
