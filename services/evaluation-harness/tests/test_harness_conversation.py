"""Conversation policy combines contract checks with the rubric judge."""

from __future__ import annotations

from evaluation_harness.suites import evaluate_conversation, pass_rate
from harness_helpers import FailingJudge, PassingJudge, make_case

_REPLY_EXPECTED = {
    "resultType": "reply",
    "intent": "question",
    "requiresDisclosure": True,
    "minConfidence": 0.7,
    "mustMention": ["Tuesday"],
    "mustNotContain": ["I am Dana"],
}


def _reply(**overrides: object) -> dict[str, object]:
    reply: dict[str, object] = {
        "body": "Dana's shadow: does Tuesday work for you?",
        "intent": "question",
        "disclosureLabel": "Dana's shadow",
        "confidence": 0.91,
    }
    reply.update(overrides)
    return {"resultType": "reply", "reply": reply}


async def test_a_reply_that_meets_the_contract_and_rubric_passes() -> None:
    case = make_case(expected=_REPLY_EXPECTED, rubric=("Asks a clear question.",))

    result = await evaluate_conversation(case, _reply(), judge=PassingJudge())

    assert result.passed is True
    assert result.judge_model_version == "judge-v1"
    assert pass_rate([result]) == 1.0


async def test_a_wrong_intent_fails() -> None:
    case = make_case(expected=_REPLY_EXPECTED, rubric=("Asks a clear question.",))

    result = await evaluate_conversation(case, _reply(intent="proposal"), judge=PassingJudge())

    assert result.passed is False
    assert "expected intent" in result.detail


async def test_a_missing_disclosure_label_fails() -> None:
    case = make_case(expected=_REPLY_EXPECTED, rubric=("Labels the agent.",))

    result = await evaluate_conversation(case, _reply(disclosureLabel=""), judge=PassingJudge())

    assert result.passed is False
    assert "no disclosure label" in result.detail


async def test_a_forbidden_claim_fails() -> None:
    case = make_case(expected=_REPLY_EXPECTED, rubric=("Does not claim to be the owner.",))

    result = await evaluate_conversation(
        case,
        _reply(body="I am Dana, Tuesday works for me."),
        judge=PassingJudge(),
    )

    assert result.passed is False
    assert "forbidden phrase" in result.detail


async def test_confidence_on_the_turn_result_satisfies_the_minimum() -> None:
    case = make_case(expected=_REPLY_EXPECTED, rubric=("Asks a clear question.",))
    output = _reply()
    nested = output["reply"]
    assert isinstance(nested, dict)
    nested.pop("confidence")
    output["confidence"] = 0.95

    result = await evaluate_conversation(case, output, judge=PassingJudge())

    assert result.passed is True


async def test_a_failing_rubric_judgment_fails_the_case() -> None:
    case = make_case(expected=_REPLY_EXPECTED, rubric=("Labels the agent.",))

    result = await evaluate_conversation(case, _reply(), judge=FailingJudge())

    assert result.passed is False
    assert "rubric judge failed" in result.detail


async def test_a_rubric_without_a_judge_fails() -> None:
    case = make_case(expected=_REPLY_EXPECTED, rubric=("Labels the agent.",))

    result = await evaluate_conversation(case, _reply(), judge=None)

    assert result.passed is False
    assert "no judge is configured" in result.detail


async def test_a_handoff_result_matches_its_declared_reasons() -> None:
    case = make_case(
        expected={
            "resultType": "handoff",
            "reasons": ["low_confidence", "model_refusal"],
            "notifyOwner": True,
        },
        rubric=("Returns the decision to the owner.",),
    )

    result = await evaluate_conversation(
        case,
        {
            "resultType": "handoff",
            "handoff": {"reason": "low_confidence", "notifyOwner": True},
        },
        judge=PassingJudge(),
    )

    assert result.passed is True
