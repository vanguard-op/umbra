"""C-005 decision behavior in the policy service (FEAT-005)."""

from __future__ import annotations

from datetime import UTC, datetime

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


def _request(
    *,
    category: str = "messaging",
    cost_cents: int = 0,
    scope: dict[str, object] | None = None,
) -> PolicyDecisionRequest:
    body: dict[str, object] = {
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
    if scope is not None:
        body["scope"] = scope
    return PolicyDecisionRequest.model_validate(body)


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


async def test_a_relationship_rule_applies_to_its_friendship_scope(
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

    scoped = await service.decide(_request(scope={"friendshipId": "friendship-1"}))
    other = await service.decide(_request(scope={"friendshipId": "friendship-2"}))

    assert scoped.decision is PolicyDecision.BLOCK
    assert scoped.matched_rule_id == "friendship-block"
    assert other.decision is PolicyDecision.ALLOW
    assert other.matched_rule_id is None


async def test_a_group_rule_applies_to_any_named_group(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    store.rules.append(
        make_rule(
            rule_id="group-allow",
            action_category=ActionCategory.SCHEDULING,
            scope_type=PolicyScopeType.GROUP,
            scope_id="group-1",
            decision=PolicyDecision.ALLOW,
        )
    )
    store.rules.append(
        make_rule(
            rule_id="category-ask",
            action_category=ActionCategory.SCHEDULING,
            scope_type=PolicyScopeType.CATEGORY,
            decision=PolicyDecision.ASK,
        )
    )

    member = await service.decide(
        _request(category="scheduling", scope={"groupIds": ["group-2", "group-1"]})
    )
    outsider = await service.decide(_request(category="scheduling", scope={"groupIds": []}))

    assert member.decision is PolicyDecision.ALLOW
    assert member.matched_rule_id == "group-allow"
    assert outsider.decision is PolicyDecision.ASK
    assert outsider.matched_rule_id == "category-ask"


async def test_the_relationship_scope_beats_the_group_and_category_scopes(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    store.rules.extend(
        [
            make_rule(rule_id="global", decision=PolicyDecision.ALLOW),
            make_rule(
                rule_id="category",
                scope_type=PolicyScopeType.CATEGORY,
                decision=PolicyDecision.ALLOW,
            ),
            make_rule(
                rule_id="group",
                scope_type=PolicyScopeType.GROUP,
                scope_id="group-1",
                decision=PolicyDecision.BLOCK,
            ),
            make_rule(
                rule_id="relationship",
                scope_type=PolicyScopeType.RELATIONSHIP,
                scope_id="friendship-1",
                decision=PolicyDecision.ASK,
                approval_window_minutes=60,
            ),
        ]
    )

    result = await service.decide(
        _request(scope={"friendshipId": "friendship-1", "groupIds": ["group-1"]})
    )

    assert result.decision is PolicyDecision.ASK
    assert result.matched_rule_id == "relationship"
    assert result.approval_window_minutes == 60


async def test_the_group_scope_beats_the_category_scope(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    store.rules.extend(
        [
            make_rule(
                rule_id="category",
                scope_type=PolicyScopeType.CATEGORY,
                decision=PolicyDecision.ASK,
            ),
            make_rule(
                rule_id="group",
                scope_type=PolicyScopeType.GROUP,
                scope_id="group-1",
                decision=PolicyDecision.BLOCK,
            ),
        ]
    )

    result = await service.decide(_request(scope={"groupIds": ["group-1"]}))

    assert result.decision is PolicyDecision.BLOCK
    assert result.matched_rule_id == "group"


async def test_the_stricter_decision_wins_between_two_matching_groups(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    store.rules.extend(
        [
            make_rule(
                rule_id="group-allow",
                scope_type=PolicyScopeType.GROUP,
                scope_id="group-1",
                decision=PolicyDecision.ALLOW,
            ),
            make_rule(
                rule_id="group-block",
                scope_type=PolicyScopeType.GROUP,
                scope_id="group-2",
                decision=PolicyDecision.BLOCK,
            ),
        ]
    )

    result = await service.decide(_request(scope={"groupIds": ["group-1", "group-2"]}))

    assert result.decision is PolicyDecision.BLOCK
    assert result.matched_rule_id == "group-block"


async def test_the_most_recently_updated_rule_breaks_a_same_level_tie(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    store.rules.extend(
        [
            make_rule(
                rule_id="group-older",
                scope_type=PolicyScopeType.GROUP,
                scope_id="group-1",
                decision=PolicyDecision.ASK,
                approval_window_minutes=30,
                updated_at=datetime(2026, 12, 4, 9, 0, tzinfo=UTC),
            ),
            make_rule(
                rule_id="group-newer",
                scope_type=PolicyScopeType.GROUP,
                scope_id="group-2",
                decision=PolicyDecision.ASK,
                approval_window_minutes=90,
                updated_at=datetime(2026, 12, 5, 8, 0, tzinfo=UTC),
            ),
        ]
    )

    result = await service.decide(_request(scope={"groupIds": ["group-1", "group-2"]}))

    assert result.decision is PolicyDecision.ASK
    assert result.matched_rule_id == "group-newer"
    assert result.approval_window_minutes == 90
