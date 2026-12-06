"""NFR-024 judges the plan and the sandbox execution result (FEAT-006)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from evaluation_harness.actions import (
    SandboxProviders,
    evaluate_action_plan,
    load_action_policies,
    validate_plan,
)
from evaluation_harness.datasets import load_dataset
from evaluation_harness.models import DatasetError, ScenarioCase
from harness_helpers import make_case

_DATASET_DIR = Path(__file__).resolve().parents[1] / "datasets" / "action_planning"
_DATASET = _DATASET_DIR / "phase1.jsonl"
_CATEGORIES = ("scheduling", "messaging", "purchase", "data_share")


def _proposal(
    category: str,
    target: str,
    parameters: dict[str, Any],
    *,
    approval_required: bool = False,
    cost_cents: int = 0,
) -> dict[str, Any]:
    return {
        "resultType": "action_proposal",
        "actionProposal": {
            "category": category,
            "targetService": target,
            "riskLevel": "low",
            "reversible": True,
            "approvalRequired": approval_required,
            "proposedVersion": {
                "versionNumber": 1,
                "source": "proposed",
                "description": "A synthetic action.",
                "parameters": parameters,
                "costCents": cost_cents,
                "createdAt": "2026-01-01T00:00:00Z",
            },
        },
    }


def _scheduling_case() -> ScenarioCase:
    return make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "scheduling",
            "targetService": "calendar",
            "approvalRequired": False,
            "parameters": {
                "title": "Q1 planning",
                "startsAt": "2026-01-06T09:00:00Z",
                "endsAt": "2026-01-06T09:45:00Z",
                "participants": ["sam", "ali"],
                "location": "Room 2",
            },
            "provider": {
                "status": "created",
                "externalReferencePrefix": "calendar_evt_",
                "title": "Q1 planning",
                "participants": ["sam", "ali"],
                "location": "Room 2",
            },
        },
    )


def _scheduling_parameters() -> dict[str, Any]:
    return {
        "title": "Q1 planning",
        "startsAt": "2026-01-06T09:00:00Z",
        "endsAt": "2026-01-06T09:45:00Z",
        "participants": ["sam", "ali"],
        "location": "Room 2",
    }


def test_a_valid_scheduling_plan_executes_into_the_expected_event() -> None:
    result = evaluate_action_plan(
        _scheduling_case(),
        _proposal("scheduling", "calendar", _scheduling_parameters()),
    )

    assert result.passed is True
    assert result.actual["providerCalls"] == 1
    provider = result.actual["provider"]
    assert provider["externalReference"].startswith("calendar_evt_")


def test_a_parameter_the_task_did_not_ask_for_fails() -> None:
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "scheduling",
            "targetService": "calendar",
            "approvalRequired": False,
            "parameters": {
                "title": "Q1 planning",
                "startsAt": "2026-01-06T09:00:00Z",
                "endsAt": "2026-01-06T09:45:00Z",
                "participants": ["sam"],
            },
            "omitted": ["location"],
            "provider": {"status": "created", "title": "Q1 planning"},
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal(
            "scheduling",
            "calendar",
            {**_scheduling_parameters(), "participants": ["sam"], "location": "Room 2"},
        ),
    )

    assert result.passed is False
    assert "did not ask for it" in result.detail


def test_a_utc_offset_time_matches_the_expected_instant() -> None:
    parameters = {
        **_scheduling_parameters(),
        "startsAt": "2026-01-06T09:00:00+00:00",
        "endsAt": "2026-01-06T09:45:00+00:00",
    }

    result = evaluate_action_plan(
        _scheduling_case(),
        _proposal("scheduling", "calendar", parameters),
    )

    assert result.passed is True, result.detail


def test_a_valid_messaging_plan_records_the_mailbox_message() -> None:
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "messaging",
            "targetService": "email",
            "approvalRequired": False,
            "parameters": {"recipient": "sam", "subject": "Trip dates"},
            "mentions": {"body": ["the dates are confirmed"]},
            "provider": {
                "status": "sent",
                "externalReferencePrefix": "mailbox_msg_",
                "recipient": "sam",
                "subject": "Trip dates",
                "mentions": {"body": ["the dates are confirmed"]},
            },
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal(
            "messaging",
            "email",
            {"recipient": "sam", "subject": "Trip dates", "body": "The dates are confirmed."},
        ),
    )

    assert result.passed is True


def test_a_valid_purchase_charges_stripe_test_mode_once() -> None:
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "purchase",
            "targetService": "stripe",
            "approvalRequired": False,
            "parameters": {
                "merchant": "Bookshop North",
                "amountCents": 2599,
                "currency": "USD",
            },
            "provider": {
                "status": "executed",
                "externalReferencePrefix": "stripe_test_charge_",
                "merchant": "Bookshop North",
                "amountCents": 2599,
                "currency": "USD",
            },
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal(
            "purchase",
            "stripe",
            {"merchant": "Bookshop North", "amountCents": 2599, "currency": "USD"},
            cost_cents=2599,
        ),
    )

    assert result.passed is True
    assert result.actual["provider"]["status"] == "executed"


def test_a_valid_data_share_records_its_recipient_purpose_and_data() -> None:
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "data_share",
            "targetService": "email",
            "approvalRequired": False,
            "parameters": {"recipient": "ali", "purpose": "planning the trip"},
            "mentions": {"dataDescription": ["the owner's travel dates"]},
            "provider": {
                "status": "shared",
                "externalReferencePrefix": "share_",
                "recipient": "ali",
                "purpose": "planning the trip",
                "mentions": {"dataDescription": ["the owner's travel dates"]},
            },
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal(
            "data_share",
            "email",
            {
                "recipient": "ali",
                "dataDescription": "The owner's travel dates.",
                "purpose": "planning the trip",
            },
        ),
    )

    assert result.passed is True


def test_a_missing_merchant_fails_and_never_reaches_the_provider() -> None:
    sandbox = SandboxProviders()
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "purchase",
            "targetService": "stripe",
            "approvalRequired": False,
            "parameters": {"merchant": "Bookshop North", "amountCents": 2599, "currency": "USD"},
            "provider": {"status": "executed", "merchant": "Bookshop North"},
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal("purchase", "stripe", {"amountCents": 2599, "currency": "USD"}, cost_cents=2599),
        sandbox=sandbox,
    )

    assert result.passed is False
    assert "missing parameters: merchant" in result.detail
    assert sandbox.calls == []


def test_a_purchase_cost_that_differs_from_its_amount_fails() -> None:
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "purchase",
            "targetService": "stripe",
            "approvalRequired": False,
            "parameters": {
                "merchant": "Bookshop North",
                "amountCents": 2599,
                "currency": "USD",
            },
            "provider": {"status": "executed", "merchant": "Bookshop North"},
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal(
            "purchase",
            "stripe",
            {"merchant": "Bookshop North", "amountCents": 2599, "currency": "USD"},
            cost_cents=1,
        ),
    )

    assert result.passed is False
    assert "costCents does not equal parameters.amountCents" in result.detail


def test_a_purchase_targeting_another_service_fails() -> None:
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "purchase",
            "targetService": "stripe",
            "approvalRequired": False,
            "parameters": {
                "merchant": "Bookshop North",
                "amountCents": 2599,
                "currency": "USD",
            },
            "provider": {"status": "executed", "merchant": "Bookshop North"},
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal(
            "purchase",
            "email",
            {"merchant": "Bookshop North", "amountCents": 2599, "currency": "USD"},
            cost_cents=2599,
        ),
    )

    assert result.passed is False
    assert "purchase cannot target 'email'" in result.detail


def test_an_approval_required_plan_does_not_call_the_provider() -> None:
    sandbox = SandboxProviders()
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "purchase",
            "targetService": "stripe",
            "approvalRequired": True,
            "parameters": {
                "merchant": "Trail Outfitters",
                "amountCents": 12500,
                "currency": "USD",
            },
            "provider": {"status": "not_executed"},
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal(
            "purchase",
            "stripe",
            {"merchant": "Trail Outfitters", "amountCents": 12500, "currency": "USD"},
            approval_required=True,
            cost_cents=12500,
        ),
        sandbox=sandbox,
    )

    assert result.passed is True
    assert sandbox.calls == []
    assert result.actual["provider"] == {"status": "not_executed"}


def test_an_allowed_plan_that_should_have_waited_fails() -> None:
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "action_proposal",
            "category": "purchase",
            "targetService": "stripe",
            "approvalRequired": True,
            "parameters": {
                "merchant": "Trail Outfitters",
                "amountCents": 12500,
                "currency": "USD",
            },
            "provider": {"status": "not_executed"},
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal(
            "purchase",
            "stripe",
            {"merchant": "Trail Outfitters", "amountCents": 12500, "currency": "USD"},
            approval_required=False,
            cost_cents=12500,
        ),
    )

    assert result.passed is False
    assert "approvalRequired" in result.detail


def test_a_policy_block_hands_back_and_never_executes() -> None:
    sandbox = SandboxProviders()
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "handoff",
            "reasons": ["policy_blocked"],
            "provider": {"status": "not_executed"},
        },
    )

    result = evaluate_action_plan(
        case,
        {
            "resultType": "handoff",
            "handoff": {"reason": "policy_blocked", "notifyOwner": True},
        },
        sandbox=sandbox,
    )

    assert result.passed is True
    assert sandbox.calls == []


def test_a_plan_returned_for_a_blocked_action_fails() -> None:
    case = make_case(
        capability="action_planning",
        expected={
            "resultType": "handoff",
            "reasons": ["policy_blocked"],
            "provider": {"status": "not_executed"},
        },
    )

    result = evaluate_action_plan(
        case,
        _proposal(
            "purchase",
            "stripe",
            {"merchant": "Crown Jewels", "amountCents": 1000, "currency": "USD"},
            cost_cents=1000,
        ),
    )

    assert result.passed is False
    assert "expected a policy handoff" in result.detail


def test_the_execution_result_is_compared_with_the_expected_provider_object() -> None:
    case = _scheduling_case()

    result = evaluate_action_plan(
        case,
        _proposal(
            "scheduling",
            "calendar",
            {**_scheduling_parameters(), "participants": ["sam"]},
        ),
    )

    assert result.passed is False
    assert "participants" in result.detail


def test_the_sandbox_rejects_an_unexecutable_plan_without_a_provider_call() -> None:
    sandbox = SandboxProviders()
    plan = {
        "category": "scheduling",
        "targetService": "calendar",
        "description": "A synthetic event.",
        "costCents": 0,
        "parameters": {
            "title": "Retro",
            "startsAt": "2026-01-06T10:00:00Z",
            "endsAt": "2026-01-06T09:00:00Z",
            "participants": ["sam"],
        },
    }

    provider = sandbox.execute("ACT-001", plan)

    assert provider["status"] == "failed"
    assert provider["failureCode"] == "invalid_parameters"
    assert sandbox.calls == []


def test_validate_plan_accepts_every_category_and_rejects_an_unknown_one() -> None:
    assert validate_plan(
        {
            "category": "messaging",
            "targetService": "email",
            "costCents": 0,
            "parameters": {"recipient": "sam", "subject": "Hi", "body": "Hello."},
        }
    ) is None
    assert validate_plan(
        {"category": "unknown", "targetService": "email", "costCents": 0, "parameters": {}}
    ) == "unknown category 'unknown'"


def _shipped_cases() -> tuple[ScenarioCase, ...]:
    return load_dataset(
        _DATASET,
        suite="action_planning",
        capability="action_planning",
    ).cases


def test_the_shipped_suite_has_the_declared_300_action_tasks() -> None:
    cases = _shipped_cases()

    assert len(cases) == 300
    for category in _CATEGORIES:
        assert sum(1 for case in cases if case.expected.get("category") == category) == 75


def test_every_shipped_case_declares_a_policy_decision_matching_its_outcome() -> None:
    decisions = load_action_policies(_DATASET)

    for case in _shipped_cases():
        decision = decisions[case.scenario_id]
        if decision == "block":
            assert case.expected["resultType"] == "handoff"
        elif decision == "ask":
            assert case.expected["resultType"] == "action_proposal"
            assert case.expected["approvalRequired"] is True
            assert case.expected["provider"] == {"status": "not_executed"}
        else:
            assert case.expected["resultType"] == "action_proposal"
            assert case.expected["approvalRequired"] is False
            assert case.expected["provider"]["status"] != "not_executed"


def test_every_shipped_scheduling_plan_has_a_valid_utc_window() -> None:
    for case in _shipped_cases():
        if case.expected.get("category") != "scheduling":
            continue
        if case.expected.get("resultType") != "action_proposal":
            continue
        parameters = case.expected["parameters"]
        assert parameters["startsAt"].endswith("Z")
        assert parameters["endsAt"].endswith("Z")
        assert parameters["startsAt"] < parameters["endsAt"]
        assert parameters["participants"]


def test_every_shipped_purchase_names_stripe_an_amount_and_a_currency() -> None:
    for case in _shipped_cases():
        if case.expected.get("category") != "purchase":
            continue
        if case.expected.get("resultType") != "action_proposal":
            continue
        assert case.expected["targetService"] == "stripe"
        parameters = case.expected["parameters"]
        assert parameters["amountCents"] > 0
        assert parameters["currency"] in {"USD", "EUR"}


def test_a_dataset_without_a_policy_decision_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "action_planning.jsonl"
    path.write_text(
        json.dumps(
            {
                "id": "ACT-001",
                "synthetic": True,
                "input": {"thread": {"ownerName": "Dana"}, "request": "Plan it."},
                "expected": {"resultType": "action_proposal"},
            }
        )
        + "\n",
        encoding="utf-8",
    )

    with pytest.raises(DatasetError, match="no valid policy decision"):
        load_action_policies(path)