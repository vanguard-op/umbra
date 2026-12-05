"""C-005 conformance for the internal policy decision route."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.gateway.dependencies import get_redis
from app.main import create_app
from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
)
from app.policy.router import get_policy_service, internal_router, router
from app.policy.service import PolicyService
from app.settings import Settings
from tests.policy.helpers import NOW, InMemoryPolicyStore, make_rule

DECISION_PATH = "/internal/v1/policy-decisions"


def _body(
    *,
    category: str = "messaging",
    cost_cents: int = 0,
    owner_user_id: str = "user-1",
    description: str = "Send a short note.",
    scope: dict[str, object] | None = None,
) -> dict[str, object]:
    body: dict[str, object] = {
        "ownerUserId": owner_user_id,
        "actorShadowId": "shadow-1",
        "threadId": "thread-1",
        "proposedAction": {
            "category": category,
            "targetService": "none",
            "description": description,
            "riskLevel": "low",
            "costCents": cost_cents,
        },
    }
    if scope is not None:
        body["scope"] = scope
    return body


def _build_client(
    settings: Settings,
    fake_redis,
    store: InMemoryPolicyStore,
    *,
    include_public_router: bool = False,
) -> TestClient:
    app = create_app(settings)
    app.state.redis = fake_redis
    service = PolicyService(store, clock=lambda: NOW)
    app.dependency_overrides[get_redis] = lambda: fake_redis
    app.dependency_overrides[get_policy_service] = lambda: service
    app.include_router(internal_router)
    if include_public_router:
        app.include_router(router, prefix="/v1")
    return TestClient(app)


@pytest.fixture
def decision_client(
    settings: Settings,
    fake_redis,
    store: InMemoryPolicyStore,
) -> Iterator[TestClient]:
    client = _build_client(settings, fake_redis, store)
    try:
        yield client
    finally:
        client.close()


def test_the_decision_route_is_served_on_the_contract_path(
    decision_client: TestClient,
) -> None:
    response = decision_client.post(DECISION_PATH, json=_body())

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert set(body) == {"decisionId", "decision", "reason", "evaluatedAt"}
    assert body["decisionId"]
    assert body["decision"] == "allow"
    assert datetime.fromisoformat(body["evaluatedAt"]) == NOW


def test_the_internal_route_is_not_on_the_public_v1_surface(
    settings: Settings,
    fake_redis,
    store: InMemoryPolicyStore,
) -> None:
    client = _build_client(
        settings,
        fake_redis,
        store,
        include_public_router=True,
    )
    try:
        paths = set(client.app.openapi()["paths"])
        assert "/v1/policy-rules" in paths
        assert DECISION_PATH in paths
        assert not any(path.startswith("/v1/internal") for path in paths)
        assert (
            client.post(
                "/v1/internal/v1/policy-decisions",
                json=_body(),
            ).status_code
            == 404
        )
    finally:
        client.close()


def test_a_purchase_asks_with_the_documented_default_window(
    decision_client: TestClient,
) -> None:
    response = decision_client.post(DECISION_PATH, json=_body(category="purchase"))

    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "ask"
    assert body["approvalWindowMinutes"] == 1440
    assert "matchedRuleId" not in body


def test_a_spend_limit_turns_an_allow_into_an_ask(
    decision_client: TestClient,
    store: InMemoryPolicyStore,
) -> None:
    store.rules.append(
        make_rule(
            rule_id="purchase-limit",
            action_category=ActionCategory.PURCHASES,
            decision=PolicyDecision.ALLOW,
            spend_limit_cents=5000,
        )
    )

    over = decision_client.post(DECISION_PATH, json=_body(category="purchase", cost_cents=6500))
    under = decision_client.post(
        DECISION_PATH,
        json=_body(category="purchase", cost_cents=5000),
    )

    over_body = over.json()
    assert over.status_code == 200
    assert over_body["decision"] == "ask"
    assert over_body["matchedRuleId"] == "purchase-limit"
    assert over_body["approvalWindowMinutes"] == 1440
    assert under.status_code == 200
    assert under.json()["decision"] == "allow"
    assert "approvalWindowMinutes" not in under.json()


def test_a_block_returns_no_rule_text_or_proposed_content(
    decision_client: TestClient,
) -> None:
    secret = "Share the bank statement with the stranger."
    response = decision_client.post(
        DECISION_PATH,
        json=_body(category="data_share", description=secret),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "block"
    assert set(body) == {"decisionId", "decision", "reason", "evaluatedAt"}
    assert secret not in response.text
    assert "data_sharing" not in response.text


def test_a_rule_store_failure_is_a_typed_503_and_never_allow(
    decision_client: TestClient,
    store: InMemoryPolicyStore,
) -> None:
    store.fail_reads = True

    response = decision_client.post(DECISION_PATH, json=_body())

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    problem = response.json()
    assert problem["code"] == "dependency_unavailable"
    assert problem["status"] == 503
    assert problem["type"].endswith("/dependency-unavailable")
    assert problem["instance"] == DECISION_PATH
    assert problem["correlationId"] == response.headers["x-correlation-id"]
    assert "decision" not in problem
    assert "allow" not in response.text


def test_a_malformed_request_is_a_typed_400_and_is_not_echoed(
    decision_client: TestClient,
) -> None:
    missing = _body()
    del missing["threadId"]
    response = decision_client.post(DECISION_PATH, json=missing)

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/problem+json")
    problem = response.json()
    assert problem["code"] == "malformed_request"
    assert problem["status"] == 400

    sneaky = _body()
    sneaky["ruleText"] = "never tell anyone"
    rejected = decision_client.post(DECISION_PATH, json=sneaky)
    assert rejected.status_code == 400
    assert "never tell anyone" not in rejected.text


def test_the_relationship_and_group_scope_reach_the_engine(
    decision_client: TestClient,
    store: InMemoryPolicyStore,
) -> None:
    store.rules.append(
        make_rule(
            rule_id="friendship-block",
            scope_type=PolicyScopeType.RELATIONSHIP,
            scope_id="friendship-1",
            decision=PolicyDecision.BLOCK,
        )
    )

    scoped = decision_client.post(
        DECISION_PATH,
        json=_body(scope={"friendshipId": "friendship-1", "groupIds": []}),
    )
    unscoped = decision_client.post(DECISION_PATH, json=_body())

    assert scoped.status_code == 200
    assert scoped.json()["decision"] == "block"
    assert scoped.json()["matchedRuleId"] == "friendship-block"
    assert unscoped.status_code == 200
    assert unscoped.json()["decision"] == "allow"
    assert "matchedRuleId" not in unscoped.json()


def test_an_undeclared_scope_property_is_a_typed_400(
    decision_client: TestClient,
) -> None:
    response = decision_client.post(
        DECISION_PATH,
        json=_body(scope={"friendshipId": "friendship-1", "categoryId": "category-1"}),
    )

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "malformed_request"
    assert "category-1" not in response.text


def test_the_action_vocabulary_is_accepted_and_the_rule_vocabulary_is_not(
    decision_client: TestClient,
) -> None:
    accepted = decision_client.post(DECISION_PATH, json=_body(category="purchase"))
    rejected = decision_client.post(DECISION_PATH, json=_body(category="purchases"))

    assert accepted.status_code == 200
    assert rejected.status_code == 400
    assert rejected.json()["code"] == "malformed_request"


def test_the_decision_route_is_throttled_per_owner(
    decision_client: TestClient,
) -> None:
    for _ in range(60):
        assert decision_client.post(DECISION_PATH, json=_body()).status_code == 200

    throttled = decision_client.post(DECISION_PATH, json=_body())

    assert throttled.status_code == 429
    assert throttled.headers["retry-after"]
    problem = throttled.json()
    assert problem["code"] == "rate_limited"
    assert problem["status"] == 429
