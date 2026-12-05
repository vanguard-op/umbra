"""C-005 decision behavior in the policy service (FEAT-005)."""

from __future__ import annotations

import pytest

from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
)
from app.policy.schemas import PolicyDecisionRequest
from app.policy.service import PolicyService, PolicyStoreUnavailable
from tests.policy.helpers import NOW, InMemoryPolicyStore, make_rule


def _service(store: InMemoryPolicyStore) -> PolicyService:
    return PolicyService(store, clock=lambda: NOW)


def _request(*, category: str = "messaging", cost_cents: int = 0) -> PolicyDecisionRequest:
    return PolicyDecisionRequest.model_validate(
        {
            "ownerUserId": "user-1",
            "actorShadowId": "shadow-1",
            "threadId": "thread-1",
            "proposedAction": {
                "category": category,
                "targetService": "none",
                "description": "Book a table for two.",
                "riskLevel": "low",
                "costCents": cost_cents,
            },
        }
    )


@pytest.mark.parametrize(
    ("action_category", "policy_category"),
    [
        ("messaging", ActionCategory.MESSAGING),
        ("scheduling", ActionCategory.SCHEDULING),
        ("purchase", ActionCategory.PURCHASES),
        ("data_share", ActionCategory.DATA_SHARING),
    ],
)
async def test_action_categories_resolve_against_policy_categories(
    store: InMemoryPolicyStore,
    action_category: str,
    policy_category: ActionCategory,
) -> None:
    service = _service(store)
    store.rules.append(
        make_rule(
            rule_id=f"block-{policy_category.value}",
            action_category=policy_category,
            decision=PolicyDecision.BLOCK,
        )
    )

    result = await service.decide(_request(category=action_category))

    assert result.decision is PolicyDecision.BLOCK
    assert result.matched_rule_id == f"block-{policy_category.value}"


async def test_a_purchase_over_the_spend_limit_requires_approval(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    store.rules.append(
        make_rule(
            rule_id="purchase-limit",
            action_category=ActionCategory.PURCHASES,
            decision=PolicyDecision.ALLOW,
            spend_limit_cents=5000,
        )
    )

    over = await service.decide(_request(category="purchase", cost_cents=6500))
    under = await service.decide(_request(category="purchase", cost_cents=5000))

    assert over.decision is PolicyDecision.ASK
    assert over.matched_rule_id == "purchase-limit"
    assert over.approval_window_minutes == 1440
    assert under.decision is PolicyDecision.ALLOW
    assert under.approval_window_minutes is None


async def test_an_ask_rule_carries_its_configured_window(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    store.rules.append(
        make_rule(
            rule_id="ask-short",
            action_category=ActionCategory.SCHEDULING,
            decision=PolicyDecision.ASK,
            approval_window_minutes=120,
        )
    )

    result = await service.decide(_request(category="scheduling"))

    assert result.decision is PolicyDecision.ASK
    assert result.approval_window_minutes == 120


async def test_the_decision_is_read_only_and_uses_the_injected_clock(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    before = list(store.rules)

    first = await service.decide(_request())
    second = await service.decide(_request())

    assert first.evaluated_at == NOW
    assert second.evaluated_at == NOW
    assert first.decision is second.decision
    assert store.rules == before
    assert store.commits == 0


async def test_a_store_failure_raises_instead_of_answering(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    store.fail_reads = True

    with pytest.raises(PolicyStoreUnavailable):
        await service.decide(_request())

    assert store.commits == 0


async def test_a_relationship_rule_does_not_apply_without_a_scope(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    store.rules.append(
        make_rule(
            rule_id="friendship-block",
            scope_type=PolicyScopeType.RELATIONSHIP,
            scope_id="friendship-1",
            decision=PolicyDecision.BLOCK,
        )
    )

    result = await service.decide(_request())

    assert result.decision is PolicyDecision.ALLOW
    assert result.matched_rule_id is None
