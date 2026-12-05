"""The pure resolver against the FEAT-005 acceptance criteria and edge cases."""

from __future__ import annotations

from datetime import datetime

from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
)
from app.policy.defaults import DEFAULT_APPROVAL_WINDOW_MINUTES
from app.policy.resolver import PolicyReason, ResolutionScope, resolve_policy
from tests.policy.helpers import NOW, make_rule


def _resolve(rules, category: ActionCategory, **kwargs):
    return resolve_policy(rules, action_category=category, now=kwargs.pop("now", NOW), **kwargs)


def test_first_run_defaults_match_the_documented_decisions() -> None:
    expected = {
        ActionCategory.MESSAGING: PolicyDecision.ALLOW,
        ActionCategory.SCHEDULING: PolicyDecision.ALLOW,
        ActionCategory.PURCHASES: PolicyDecision.ASK,
        ActionCategory.DATA_SHARING: PolicyDecision.BLOCK,
    }

    for category, decision in expected.items():
        result = _resolve([], category)

        assert result.decision is decision
        assert result.reason is PolicyReason.DEFAULT
        assert result.matched_rule_id is None
        assert result.degraded is False


def test_default_ask_carries_the_24_hour_window() -> None:
    result = _resolve([], ActionCategory.PURCHASES)

    assert result.decision is PolicyDecision.ASK
    assert result.approval_window_minutes == 1440
    assert result.approval_window_minutes == DEFAULT_APPROVAL_WINDOW_MINUTES


def test_group_allow_overrides_a_category_ask() -> None:
    rules = [
        make_rule(
            rule_id="category-messaging",
            scope_type=PolicyScopeType.CATEGORY,
            decision=PolicyDecision.ASK,
        ),
        make_rule(
            rule_id="group-friends",
            scope_type=PolicyScopeType.GROUP,
            scope_id="group-1",
            decision=PolicyDecision.ALLOW,
        ),
    ]

    result = _resolve(
        rules,
        ActionCategory.MESSAGING,
        scope=ResolutionScope(group_ids=frozenset({"group-1"})),
    )

    assert result.decision is PolicyDecision.ALLOW
    assert result.reason is PolicyReason.GROUP_RULE
    assert result.matched_rule_id == "group-friends"


def test_ask_uses_the_matched_rules_window_or_the_default() -> None:
    rule = make_rule(
        rule_id="ask-short",
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
    )
    no_window = make_rule(
        rule_id="ask-default-window",
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
    )

    short = _resolve([rule], ActionCategory.SCHEDULING)
    defaulted = _resolve([no_window], ActionCategory.PURCHASES)

    assert short.decision is PolicyDecision.ASK
    assert short.approval_window_minutes == 120
    assert defaulted.approval_window_minutes == 1440


def test_block_wins_at_the_same_scope_and_exposes_no_rule_text() -> None:
    rules = [
        make_rule(
            rule_id="ask-group",
            scope_type=PolicyScopeType.GROUP,
            scope_id="group-1",
            decision=PolicyDecision.ASK,
        ),
        make_rule(
            rule_id="block-group",
            scope_type=PolicyScopeType.GROUP,
            scope_id="group-2",
            decision=PolicyDecision.BLOCK,
        ),
    ]

    result = _resolve(
        rules,
        ActionCategory.MESSAGING,
        scope=ResolutionScope(group_ids=frozenset({"group-1", "group-2"})),
    )

    assert result.decision is PolicyDecision.BLOCK
    assert result.matched_rule_id == "block-group"
    assert result.reason is PolicyReason.GROUP_RULE
    assert result.approval_window_minutes is None


def test_most_specific_scope_wins_over_category_and_global() -> None:
    rules = [
        make_rule(rule_id="global", scope_type=PolicyScopeType.GLOBAL),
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
        make_rule(
            rule_id="relationship",
            scope_type=PolicyScopeType.RELATIONSHIP,
            scope_id="friendship-1",
            decision=PolicyDecision.ALLOW,
        ),
    ]

    result = _resolve(
        rules,
        ActionCategory.MESSAGING,
        scope=ResolutionScope(
            relationship_id="friendship-1",
            group_ids=frozenset({"group-1"}),
        ),
    )

    assert result.decision is PolicyDecision.ALLOW
    assert result.reason is PolicyReason.RELATIONSHIP_RULE
    assert result.matched_rule_id == "relationship"


def test_fifty_dollar_limit_asks_for_a_sixty_five_dollar_purchase() -> None:
    rule = make_rule(
        rule_id="purchase-limit",
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ALLOW,
        spend_limit_cents=5000,
    )

    under = _resolve([rule], ActionCategory.PURCHASES, spend_cents=4999)
    over = _resolve([rule], ActionCategory.PURCHASES, spend_cents=6500)
    exact = _resolve([rule], ActionCategory.PURCHASES, spend_cents=5000)

    assert under.decision is PolicyDecision.ALLOW
    assert over.decision is PolicyDecision.ASK
    assert over.reason is PolicyReason.SPEND_LIMIT
    assert over.matched_rule is rule
    assert over.matched_rule_id == "purchase-limit"
    assert exact.decision is PolicyDecision.ALLOW


def test_unknown_spend_on_an_allowed_purchase_requires_approval() -> None:
    rule = make_rule(
        rule_id="purchase-limit",
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ALLOW,
        spend_limit_cents=5000,
    )

    result = _resolve([rule], ActionCategory.PURCHASES, spend_cents=None)

    assert result.decision is PolicyDecision.ASK


def test_a_cleared_limit_imposes_no_spend_cap() -> None:
    """C-001 revision 9: a cleared `PolicyRule.spendLimitCents` leaves no ceiling."""
    rule = make_rule(
        rule_id="purchase-cleared",
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ALLOW,
        spend_limit_cents=None,
    )

    result = _resolve([rule], ActionCategory.PURCHASES, spend_cents=10_000_000)

    assert result.decision is PolicyDecision.ALLOW
    assert result.reason is PolicyReason.GLOBAL_RULE


def test_zero_limit_blocks_spending_but_not_messaging() -> None:
    purchase = make_rule(
        rule_id="purchase-zero",
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ALLOW,
        spend_limit_cents=0,
    )
    messaging = make_rule(
        rule_id="messaging-zero",
        action_category=ActionCategory.MESSAGING,
        decision=PolicyDecision.ALLOW,
        spend_limit_cents=0,
    )

    assert _resolve([purchase], ActionCategory.PURCHASES, spend_cents=1).decision is (
        PolicyDecision.ASK
    )
    assert _resolve([messaging], ActionCategory.MESSAGING).decision is PolicyDecision.ALLOW


def test_quiet_hours_are_reported_without_changing_the_decision() -> None:
    rule = make_rule(
        rule_id="quiet",
        decision=PolicyDecision.ALLOW,
        quiet_start="08:00",
        quiet_end="17:00",
    )

    inside = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 5, 12, 0))
    start = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 5, 8, 0))
    end = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 5, 17, 0))
    outside = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 5, 7, 59))

    assert inside.decision is PolicyDecision.ALLOW
    assert inside.quiet_hours_active is True
    assert start.quiet_hours_active is True
    assert end.quiet_hours_active is False
    assert outside.quiet_hours_active is False


def test_an_overnight_quiet_window_wraps_midnight() -> None:
    rule = make_rule(
        rule_id="overnight",
        decision=PolicyDecision.ALLOW,
        quiet_start="22:00",
        quiet_end="07:00",
    )

    before = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 5, 21, 59))
    start = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 5, 22, 0))
    midnight = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 6, 0, 0))
    end = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 6, 7, 0))
    after = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 6, 7, 1))

    assert before.quiet_hours_active is False
    assert start.quiet_hours_active is True
    assert midnight.quiet_hours_active is True
    assert end.quiet_hours_active is False
    assert after.quiet_hours_active is False


def test_equal_quiet_bounds_mean_no_window() -> None:
    rule = make_rule(
        rule_id="equal",
        decision=PolicyDecision.ALLOW,
        quiet_start="08:00",
        quiet_end="08:00",
    )

    at_boundary = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 5, 8, 0))
    elsewhere = _resolve([rule], ActionCategory.MESSAGING, now=datetime(2026, 12, 5, 12, 0))

    assert at_boundary.quiet_hours_active is False
    assert elsewhere.quiet_hours_active is False


def test_resolution_is_deterministic_and_ignores_input_order() -> None:
    first = make_rule(rule_id="a", scope_type=PolicyScopeType.GLOBAL)
    second = make_rule(
        rule_id="b",
        scope_type=PolicyScopeType.GROUP,
        scope_id="group-1",
        decision=PolicyDecision.BLOCK,
    )
    scope = ResolutionScope(group_ids=frozenset({"group-1"}))

    one = _resolve([first, second], ActionCategory.MESSAGING, scope=scope)
    two = _resolve([second, first], ActionCategory.MESSAGING, scope=scope)

    assert one == two
    assert one.matched_rule_id == "b"


def test_a_relationship_rule_does_not_apply_to_another_friendship() -> None:
    rule = make_rule(
        rule_id="friendship-1-rule",
        scope_type=PolicyScopeType.RELATIONSHIP,
        scope_id="friendship-1",
        decision=PolicyDecision.BLOCK,
    )

    other = _resolve(
        [rule],
        ActionCategory.MESSAGING,
        scope=ResolutionScope(relationship_id="friendship-2"),
    )

    assert other.decision is PolicyDecision.ALLOW
    assert other.reason is PolicyReason.DEFAULT
