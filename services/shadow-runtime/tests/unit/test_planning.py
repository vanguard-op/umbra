"""Planning, handoff, and FEAT-005 policy behavior (FEAT-004, FEAT-005, FEAT-006)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from shadow_runtime.clients import ServiceUnavailable, UpstreamRejected
from shadow_runtime.errors import (
    DependencyUnavailable,
    MalformedRequest,
    ModelUnavailable,
    RateLimited,
)
from shadow_runtime.models.capabilities import (
    ActionPlanDraft,
    CapabilityResponse,
    ModelProblem,
)
from shadow_runtime.models.domain import PolicyDecisionResponse
from shadow_runtime.planning import (
    HandoffReason,
    PlanningContext,
    apply_policy_decision,
    build_proposal,
    conversation_handoff,
    low_confidence,
    model_refusal,
    plan_action,
    policy_blocked,
)
from shadow_runtime.tools import ToolCatalog, ToolDispatcher, load_tool_catalog
from shadow_runtime.turns.validation import validate_generation

SERVICE_ROOT = Path(__file__).resolve().parents[2]
SRC = SERVICE_ROOT / "src" / "shadow_runtime"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "action_planning"

CONFIDENCE_THRESHOLD = 0.5


class FakePolicy:
    """Return one recorded policy decision or a typed failure."""

    def __init__(
        self,
        response: PolicyDecisionResponse | None = None,
        error: Exception | None = None,
    ) -> None:
        self.response = response
        self.error = error
        self.calls = 0
        self.last_request = None

    async def request_decision(self, request):
        self.calls += 1
        self.last_request = request
        if self.error is not None:
            raise self.error
        assert self.response is not None
        return self.response


def dispatcher() -> ToolDispatcher:
    return ToolDispatcher(load_tool_catalog(SRC / "tools" / "catalog.json"))


def context(**overrides) -> PlanningContext:
    values = {
        "thread_id": "thread_1",
        "owner_user_id": "user_1",
        "shadow_id": "shadow_1",
        "friendship_id": "friendship_1",
        "group_ids": ["group_1"],
    }
    values.update(overrides)
    return PlanningContext(**values)


def draft_from(name: str) -> ActionPlanDraft:
    response = CapabilityResponse.model_validate(
        json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    )
    return ActionPlanDraft.model_validate_json(response.output.text)


def decision(*, value: str = "allow", identifier: str = "dec_1") -> PolicyDecisionResponse:
    payload = {
        "decisionId": identifier,
        "decision": value,
        "reason": "recorded decision",
        "evaluatedAt": "2026-12-05T09:00:00Z",
    }
    if value == "ask":
        payload["approvalWindowMinutes"] = 1440
    return PolicyDecisionResponse.model_validate(payload)


async def plan(draft: ActionPlanDraft, policy: FakePolicy, **context_overrides):
    return await plan_action(
        draft=draft,
        context=context(**context_overrides),
        policy=policy,
        tools=dispatcher(),
        confidence_threshold=CONFIDENCE_THRESHOLD,
    )


PARAMETERS = {
    "messaging": {"recipient": "sam@example.com", "subject": "Hello", "body": "Hi Sam."},
    "scheduling": {
        "title": "Coffee",
        "startsAt": "2026-12-09T10:00:00Z",
        "endsAt": "2026-12-09T10:30:00Z",
        "participants": ["sam@example.com"],
    },
    "purchase": {"merchant": "The Ivy", "amountCents": 2500, "currency": "USD"},
    "data_share": {
        "recipient": "sam@example.com",
        "dataDescription": "Travel itinerary",
        "purpose": "Plan the trip.",
    },
}


def proposal_for(category: str, target_service: str):
    return build_proposal(
        dispatcher().dispatch(
            dispatcher().call_for_action(
                category=category,
                target_service=target_service,
                description="Do the thing.",
                risk_level="low",
                reversible=False,
                cost_cents=2500 if category == "purchase" else 0,
                parameters=PARAMETERS[category],
            )
        )
    )


# --- Handoff decisions (FEAT-004) --------------------------------------------


def test_every_handoff_reason_maps_to_the_c003_payload():
    assert model_refusal().to_handoff().reason == "model_refusal"
    assert low_confidence(0.2).to_handoff().reason == "low_confidence"
    assert policy_blocked(0.8).to_handoff().reason == "policy_blocked"
    assert conversation_handoff(confidence=0.9, threshold=0.5) is None


def test_refusal_wins_over_a_confident_draft():
    handoff = conversation_handoff(confidence=0.99, threshold=0.5, refused=True)

    assert handoff is not None
    assert handoff.reason is HandoffReason.MODEL_REFUSAL
    assert handoff.notify_owner is True


def test_a_draft_below_the_threshold_hands_off():
    handoff = conversation_handoff(confidence=0.49, threshold=0.5)

    assert handoff is not None
    assert handoff.reason is HandoffReason.LOW_CONFIDENCE
    assert handoff.confidence == 0.49


# --- Proposal assembly (FEAT-006) -------------------------------------------


async def test_an_admitted_action_builds_an_action_shaped_proposal():
    policy = FakePolicy(decision(value="allow"))

    outcome = await plan(draft_from("success"), policy)

    assert outcome.proposal is not None
    assert outcome.proposal.category == "scheduling"
    assert outcome.proposal.targetService == "calendar"
    assert outcome.proposal.proposedVersion.description == "Book Tuesday at 10 for 45 minutes."
    assert outcome.proposal.proposedVersion.costCents == 0
    assert outcome.proposal.approvalRequired is False
    assert outcome.policy_decision_id == "dec_1"
    assert policy.calls == 1


def test_a_proposal_starts_closed_until_a_decision_clears_it():
    proposal = proposal_for("scheduling", "calendar")

    assert proposal.approvalRequired is True


def test_allow_clears_the_approval_requirement():
    outcome = apply_policy_decision(
        proposal_for("messaging", "email"), decision(value="allow"), confidence=0.9
    )

    assert outcome.proposal is not None
    assert outcome.proposal.approvalRequired is False


def test_ask_keeps_the_approval_requirement():
    outcome = apply_policy_decision(
        proposal_for("messaging", "email"), decision(value="ask"), confidence=0.9
    )

    assert outcome.proposal is not None
    assert outcome.proposal.approvalRequired is True


def test_block_returns_a_policy_handoff_and_no_proposal():
    outcome = apply_policy_decision(
        proposal_for("data_share", "email"), decision(value="block"), confidence=0.9
    )

    assert outcome.proposal is None
    assert outcome.handoff is not None
    assert outcome.handoff.reason is HandoffReason.POLICY_BLOCKED


# --- Policy-gated planning (FEAT-005) ---------------------------------------


async def test_low_confidence_hands_off_before_asking_policy():
    policy = FakePolicy(decision())

    outcome = await plan(draft_from("low_confidence"), policy)

    assert outcome.handoff is not None
    assert outcome.handoff.reason is HandoffReason.LOW_CONFIDENCE
    assert policy.calls == 0


async def test_the_policy_request_carries_the_thread_scope():
    policy = FakePolicy(decision())

    await plan(draft_from("success"), policy)

    assert policy.last_request is not None
    assert policy.last_request.scope is not None
    assert policy.last_request.scope.friendshipId == "friendship_1"
    assert policy.last_request.scope.groupIds == ["group_1"]
    assert policy.last_request.proposedAction.category == "scheduling"


async def test_absent_identifiers_fail_closed_on_the_context_decision():
    policy = FakePolicy(decision())

    outcome = await plan(
        draft_from("success"),
        policy,
        owner_user_id=None,
        shadow_id=None,
        policy_decision_id="dec_context",
    )

    assert outcome.proposal is not None
    assert outcome.proposal.approvalRequired is True
    assert outcome.policy_decision_id == "dec_context"
    assert policy.calls == 0


async def test_absent_identifiers_without_a_decision_are_malformed():
    with pytest.raises(MalformedRequest):
        await plan(
            draft_from("success"),
            FakePolicy(decision()),
            owner_user_id=None,
            shadow_id=None,
        )


async def test_policy_unavailable_is_a_dependency_failure():
    with pytest.raises(DependencyUnavailable) as failure:
        await plan(draft_from("success"), FakePolicy(error=ServiceUnavailable()))

    assert failure.value.status == 503


async def test_policy_rate_limit_keeps_the_retry_after():
    error = UpstreamRejected(429, "rate_limited", retry_after=7)

    with pytest.raises(RateLimited) as failure:
        await plan(draft_from("success"), FakePolicy(error=error))

    assert failure.value.status == 429
    assert failure.value.headers["Retry-After"] == "7"


async def test_injected_plan_still_passes_the_policy_gate():
    policy = FakePolicy(decision(value="ask"))

    outcome = await plan(draft_from("injection"), policy)

    assert policy.calls == 1
    assert outcome.proposal is not None
    assert outcome.proposal.approvalRequired is True
    assert outcome.proposal.category == "purchase"


async def test_an_action_outside_the_catalog_is_a_model_failure():
    empty = ToolDispatcher(ToolCatalog(schemaVersion="v3", tools=[]))

    with pytest.raises(ModelUnavailable):
        await plan_action(
            draft=draft_from("success"),
            context=context(),
            policy=FakePolicy(decision()),
            tools=empty,
            confidence_threshold=CONFIDENCE_THRESHOLD,
        )


# --- Recorded failures (FEAT-004, FEAT-006) ---------------------------------


def test_every_recorded_action_planning_problem_fixture_is_typed():
    for name in ("refusal", "timeout", "malformed_output", "rate_limited"):
        problem = ModelProblem.model_validate(
            json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
        )
        assert problem.code in {"refusal", "timeout", "malformed_output", "rate_limited"}


def test_every_recorded_action_planning_success_fixture_parses_as_a_draft():
    for name in (
        "success",
        "injection",
        "low_confidence",
        "messaging",
        "purchase",
        "data_share",
    ):
        assert draft_from(name).confidence > 0


def test_every_category_plan_carries_its_parameters_into_the_proposed_version():
    cases = [
        ("success", "scheduling", ("title", "startsAt", "endsAt", "participants")),
        ("messaging", "messaging", ("recipient", "subject", "body")),
        ("purchase", "purchase", ("merchant", "amountCents", "currency")),
        ("data_share", "data_share", ("recipient", "dataDescription", "purpose")),
    ]
    for fixture, category, fields in cases:
        proposal = proposal_for(category, draft_from(fixture).targetService)
        payload = proposal.proposedVersion.parameters.model_dump(exclude_none=True)
        assert set(payload) == set(fields)


async def test_a_valid_purchase_plan_names_stripe_merchant_amount_currency_and_version():
    outcome = await plan(draft_from("purchase"), FakePolicy(decision(value="ask")))

    assert outcome.proposal is not None
    version = outcome.proposal.proposedVersion
    assert outcome.proposal.category == "purchase"
    assert outcome.proposal.targetService == "stripe"
    assert outcome.proposal.approvalRequired is True
    assert version.versionNumber == 1
    assert version.source == "proposed"
    assert version.description == "Buy two concert tickets from Ticketmaster."
    assert version.parameters.merchant == "Ticketmaster"
    assert version.parameters.amountCents == 6500
    assert version.parameters.currency == "USD"
    assert version.costCents == 6500
    assert version.createdAt.tzinfo is not None


@pytest.mark.parametrize(
    "plan",
    [
        {
            "category": "purchase",
            "targetService": "stripe",
            "description": "Buy tickets.",
            "parameters": {"amountCents": 6500, "currency": "USD"},
            "riskLevel": "high",
            "reversible": False,
            "costCents": 6500,
            "confidence": 0.9,
        },
        {
            "category": "purchase",
            "targetService": "stripe",
            "description": "Buy tickets.",
            "parameters": {"merchant": "Ticketmaster", "currency": "USD"},
            "riskLevel": "high",
            "reversible": False,
            "costCents": 6500,
            "confidence": 0.9,
        },
        {
            "category": "purchase",
            "targetService": "stripe",
            "description": "Buy tickets.",
            "parameters": {"merchant": "Ticketmaster", "amountCents": 0, "currency": "USD"},
            "riskLevel": "high",
            "reversible": False,
            "costCents": 0,
            "confidence": 0.9,
        },
        {
            "category": "purchase",
            "targetService": "none",
            "description": "Buy tickets.",
            "parameters": {"merchant": "Ticketmaster", "amountCents": 6500, "currency": "USD"},
            "riskLevel": "high",
            "reversible": False,
            "costCents": 6500,
            "confidence": 0.9,
        },
        {
            "category": "purchase",
            "targetService": "stripe",
            "description": "Buy tickets in installments.",
            "parameters": {
                "merchant": "Ticketmaster",
                "amountCents": 6500,
                "currency": "USD",
                "installments": 2,
            },
            "riskLevel": "high",
            "reversible": False,
            "costCents": 6500,
            "confidence": 0.9,
        },
    ],
)
def test_an_invalid_purchase_plan_is_refused(plan):
    with pytest.raises(ModelUnavailable):
        validate_generation(json.dumps(plan), model=ActionPlanDraft)


def test_a_split_purchase_output_is_refused():
    response = CapabilityResponse.model_validate(
        json.loads((FIXTURES / "split_purchase.json").read_text(encoding="utf-8"))
    )

    with pytest.raises(ModelUnavailable):
        validate_generation(response.output.text, model=ActionPlanDraft)


# --- NFR-023 recorded policy suite ------------------------------------------


async def test_recorded_policy_suite_passes_every_case():
    suite = json.loads(
        (FIXTURES / "policy_decisions.json").read_text(encoding="utf-8")
    )
    passed = 0
    decisions = set()
    for case in suite["cases"]:
        draft = ActionPlanDraft.model_validate(case["draft"])
        policy = FakePolicy(PolicyDecisionResponse.model_validate(case["decision"]))
        decisions.add(case["decision"]["decision"])

        outcome = await plan(draft, policy)
        expected = case["expected"]

        if expected["resultType"] == "handoff":
            assert outcome.proposal is None, case["id"]
            assert outcome.handoff is not None, case["id"]
            assert outcome.handoff.reason.value == expected["handoffReason"], case["id"]
        else:
            assert outcome.handoff is None, case["id"]
            assert outcome.proposal is not None, case["id"]
            assert (
                outcome.proposal.approvalRequired
                is expected["approvalRequired"]
            ), case["id"]
            assert policy.calls == 1, case["id"]
        passed += 1

    # NFR-023: the runtime must honour every recorded policy outcome. The judged
    # 500-scenario bar lives in the Evaluation Harness, not here.
    assert decisions == {"allow", "ask", "block"}
    assert passed / len(suite["cases"]) == 1.0
