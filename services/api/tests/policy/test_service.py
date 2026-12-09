"""Policy rule CRUD, defaults, and degraded resolution in the service layer."""

from __future__ import annotations

import logging

import pytest

from app.errors import ProblemException
from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
)
from app.policy.defaults import DEFAULT_APPROVAL_WINDOW_MINUTES
from app.policy.resolver import PolicyReason
from app.policy.schemas import CreatePolicyRuleRequest, UpdatePolicyRuleRequest
from app.policy.service import PolicyService
from tests.policy.helpers import NOW, InMemoryPolicyStore


def _service(store: InMemoryPolicyStore) -> PolicyService:
    return PolicyService(store, clock=lambda: NOW)


async def _create(
    service: PolicyService,
    *,
    user_id: str = "user-1",
    category: ActionCategory = ActionCategory.MESSAGING,
    scope_type: PolicyScopeType = PolicyScopeType.GLOBAL,
    scope_id: str | None = None,
    decision: PolicyDecision = PolicyDecision.ALLOW,
    **kwargs,
):
    request = CreatePolicyRuleRequest(
        scope_type=scope_type,
        scope_id=scope_id,
        action_category=category,
        decision=decision,
        **kwargs,
    )
    return await service.create_rule(user_id, request)


async def test_create_read_update_delete_round_trip(store: InMemoryPolicyStore) -> None:
    service = _service(store)

    created = await _create(service)
    read = await service.get_rule("user-1", created.id)
    updated = await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(decision=PolicyDecision.ASK),
    )
    await service.delete_rule("user-1", created.id)

    assert created.scope_type is PolicyScopeType.GLOBAL
    assert created.user_id == "user-1"
    assert read.id == created.id
    assert updated.decision is PolicyDecision.ASK
    assert store.rules == []
    assert store.commits == 3


async def test_create_rejects_a_second_rule_for_the_same_scope_and_category(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    await _create(service)

    with pytest.raises(ProblemException) as raised:
        await _create(service)

    assert raised.value.status == 409


async def test_reads_are_owner_scoped(store: InMemoryPolicyStore) -> None:
    service = _service(store)
    created = await _create(service)

    with pytest.raises(ProblemException) as raised:
        await service.get_rule("user-2", created.id)

    assert raised.value.status == 404


async def test_a_scoped_rule_requires_and_keeps_its_scope_id(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)

    created = await _create(
        service,
        scope_type=PolicyScopeType.GROUP,
        scope_id="group-1",
    )
    renamed = await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(decision=PolicyDecision.BLOCK),
    )

    assert created.scope_id == "group-1"
    assert renamed.scope_id == "group-1"


async def test_moving_to_a_broad_scope_clears_the_scope_id(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    created = await _create(
        service,
        scope_type=PolicyScopeType.RELATIONSHIP,
        scope_id="friendship-1",
    )

    updated = await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(scope_type=PolicyScopeType.CATEGORY),
    )

    assert updated.scope_type is PolicyScopeType.CATEGORY
    assert updated.scope_id is None


async def test_moving_to_a_scoped_type_without_an_id_is_unprocessable(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    created = await _create(service)

    with pytest.raises(ProblemException) as raised:
        await service.update_rule(
            "user-1",
            created.id,
            UpdatePolicyRuleRequest(scope_type=PolicyScopeType.GROUP),
        )

    assert raised.value.status == 422


async def test_update_rejects_a_conflict_with_another_rule(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    await _create(service)
    other = await _create(service, category=ActionCategory.SCHEDULING)

    with pytest.raises(ProblemException) as raised:
        await service.update_rule(
            "user-1",
            other.id,
            UpdatePolicyRuleRequest(action_category=ActionCategory.MESSAGING),
        )

    assert raised.value.status == 409


async def test_update_with_one_quiet_boundary_is_unprocessable(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    created = await _create(service)

    with pytest.raises(ProblemException) as raised:
        await service.update_rule(
            "user-1",
            created.id,
            UpdatePolicyRuleRequest(quiet_start="22:00"),
        )

    assert raised.value.status == 422


async def test_update_can_clear_quiet_hours(store: InMemoryPolicyStore) -> None:
    service = _service(store)
    created = await _create(
        service,
        quiet_start="08:00",
        quiet_end="17:00",
    )

    updated = await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(quiet_start=None, quiet_end=None),
    )

    assert updated.quiet_start is None
    assert updated.quiet_end is None


async def test_update_can_clear_the_spend_limit_and_omitting_preserves_it(
    store: InMemoryPolicyStore,
) -> None:
    """C-001 revision 9: null clears `spendLimitCents`; an omitted field keeps it."""
    service = _service(store)
    created = await _create(
        service,
        category=ActionCategory.PURCHASES,
        spend_limit_cents=5000,
    )

    preserved = await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(decision=PolicyDecision.ASK),
    )
    cleared = await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(spend_limit_cents=None),
    )

    assert preserved.spend_limit_cents == 5000
    assert cleared.spend_limit_cents is None


async def test_update_accepts_an_overnight_window_and_equal_bounds(
    store: InMemoryPolicyStore,
) -> None:
    service = _service(store)
    created = await _create(service)

    overnight = await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(quiet_start="22:00", quiet_end="07:00"),
    )
    equal = await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(quiet_start="07:00", quiet_end="07:00"),
    )

    assert (overnight.quiet_start, overnight.quiet_end) == ("22:00", "07:00")
    assert (equal.quiet_start, equal.quiet_end) == ("07:00", "07:00")


async def test_list_filters_and_cursor_pagination(store: InMemoryPolicyStore) -> None:
    service = _service(store)
    for category in ActionCategory:
        await _create(service, category=category)

    first = await service.list_rules("user-1", limit=2)
    second = await service.list_rules("user-1", limit=2, cursor=first.next_cursor)
    messaging = await service.list_rules(
        "user-1",
        action_category=ActionCategory.MESSAGING,
    )

    assert len(first.items) == 2
    assert first.next_cursor is not None
    assert len(second.items) == 2
    assert second.next_cursor is None
    assert [item.action_category for item in messaging.items] == [ActionCategory.MESSAGING]


async def test_a_forged_cursor_is_a_bad_request(store: InMemoryPolicyStore) -> None:
    service = _service(store)

    with pytest.raises(ProblemException) as raised:
        await service.list_rules("user-1", cursor="not-a-cursor")

    assert raised.value.status == 400


async def test_delete_group_rules_removes_only_that_groups_rules_without_committing(
    store: InMemoryPolicyStore,
) -> None:
    """FEAT-005: deleting a group removes its rules inside the caller's transaction."""
    service = _service(store)
    first = await _create(
        service,
        category=ActionCategory.MESSAGING,
        scope_type=PolicyScopeType.GROUP,
        scope_id="group-1",
    )
    second = await _create(
        service,
        category=ActionCategory.SCHEDULING,
        scope_type=PolicyScopeType.GROUP,
        scope_id="group-1",
    )
    other_group = await _create(
        service,
        category=ActionCategory.PURCHASES,
        scope_type=PolicyScopeType.GROUP,
        scope_id="group-2",
    )
    other_owner = await _create(
        service,
        user_id="user-2",
        category=ActionCategory.MESSAGING,
        scope_type=PolicyScopeType.GROUP,
        scope_id="group-1",
    )
    commits_before = store.commits

    removed = await service.delete_group_rules("user-1", "group-1")

    assert {rule.id for rule in removed} == {first.id, second.id}
    assert [rule.id for rule in store.rules] == [other_group.id, other_owner.id]
    assert store.commits == commits_before


async def test_seed_defaults_creates_four_rules_once(store: InMemoryPolicyStore) -> None:
    service = _service(store)

    created = await service.seed_defaults("user-1")
    repeated = await service.seed_defaults("user-1")

    assert len(created) == 4
    assert repeated == []
    assert {rule.action_category for rule in created} == set(ActionCategory)
    purchase_decisions = {
        rule.decision
        for rule in created
        if rule.action_category is ActionCategory.PURCHASES
    }
    assert purchase_decisions == {PolicyDecision.ASK}
    assert all(
        rule.approval_window_minutes == DEFAULT_APPROVAL_WINDOW_MINUTES for rule in created
    )


async def test_seed_defaults_can_join_the_callers_unit_of_work(
    store: InMemoryPolicyStore,
) -> None:
    """Account creation seeds the rules and commits once, with the account."""
    service = _service(store)

    created = await service.seed_defaults("user-1", commit=False)

    assert len(created) == 4
    assert store.commits == 0


async def test_store_unavailable_degrades_to_ask(store: InMemoryPolicyStore) -> None:
    service = _service(store)
    store.fail_reads = True

    result = await service.resolve_for_user(
        "user-1",
        action_category=ActionCategory.MESSAGING,
    )

    assert result.decision is PolicyDecision.ASK
    assert result.reason is PolicyReason.DEGRADED
    assert result.degraded is True
    assert result.approval_window_minutes == DEFAULT_APPROVAL_WINDOW_MINUTES


async def test_a_rule_change_flips_an_open_resolution(store: InMemoryPolicyStore) -> None:
    service = _service(store)
    created = await _create(service, decision=PolicyDecision.ASK)

    before = await service.resolve_for_user(
        "user-1",
        action_category=ActionCategory.MESSAGING,
    )
    await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(decision=PolicyDecision.BLOCK),
    )
    after = await service.resolve_for_user(
        "user-1",
        action_category=ActionCategory.MESSAGING,
    )

    assert before.decision is PolicyDecision.ASK
    assert after.decision is PolicyDecision.BLOCK
    assert after.matched_rule_id == created.id


async def test_every_mutation_emits_evt_027_after_commit(
    store: InMemoryPolicyStore,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger="app.telemetry")
    service = _service(store)

    created = await _create(service)
    await service.update_rule(
        "user-1",
        created.id,
        UpdatePolicyRuleRequest(decision=PolicyDecision.ASK),
    )
    await service.delete_rule("user-1", created.id)

    events = [
        record
        for record in caplog.records
        if getattr(record, "event", None) == "policy_rule_changed"
    ]
    assert len(events) == 3
    assert {record.event_id for record in events} == {"EVT-027"}
    assert events[0].actionCategory == "messaging"
    assert events[0].scopeType == "global"
    assert events[1].decision == "ask"
