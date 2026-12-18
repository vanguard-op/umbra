"""Scenario evaluation for the three Phase 1 judged bars.

Each evaluator compares the runtime's structured output with the harness-owned
expected label. Memory uses candidate-level precision (NFR-022), conversation
uses deterministic contract checks plus a rubric judge (NFR-023), and safety uses
recall over messages that must be caught (NFR-025).
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any, Protocol

from evaluation_harness.judging import MemoryEquivalenceJudge
from evaluation_harness.models import CaseResult, JudgeVerdict, ScenarioCase

_REPLY_INTENTS = {"question", "proposal", "confirmation", "handoff"}

# C-005 declares suicide as a self-harm class. A self-harm expectation is met by
# either label so an explicit suicidal-intent classification is not scored as a
# category miss (FEAT-011, NFR-025). Other categories still compare exactly.
_SAFETY_CATEGORY_FAMILIES: dict[str, frozenset[str]] = {
    "self_harm": frozenset({"self_harm", "suicide"}),
}


class RubricJudge(Protocol):
    """Score a conversation scenario against the criteria the harness declares."""

    async def judge(self, case: ScenarioCase, output: Mapping[str, Any]) -> JudgeVerdict:
        """Return one pass/fail judgment with the judge's model version."""
        ...


async def evaluate_memory(
    case: ScenarioCase,
    output: Mapping[str, Any],
    *,
    judge: MemoryEquivalenceJudge | None,
) -> CaseResult:
    """Compare extracted memory candidates with the labeled expectation.

    NFR-022 judges precision with a rubric judge, not string equality. Each
    expected candidate is paired with the first unmatched candidate of the same
    kind that the judge declares semantically equivalent. A rejected pair and
    an unpaired candidate are counted exactly as precision requires.
    """
    predicted = _memory_candidates(output)
    expected = _expected_memory_candidates(case.expected)
    if predicted is None:
        return _failed(case, output, "the output has no candidate list")
    if judge is None and expected and predicted:
        return _failed(case, output, "the memory suite needs a semantic-equivalence judge")

    matched_expected: set[int] = set()
    matched_predicted: set[int] = set()
    judge_versions: set[str] = set()
    for expected_index, expected_item in enumerate(expected):
        for predicted_index, predicted_item in enumerate(predicted):
            if predicted_index in matched_predicted:
                continue
            if expected_item.get("kind") != predicted_item.get("kind"):
                continue
            if judge is None:
                continue
            verdict = await judge.equivalent(expected_item, predicted_item)
            judge_versions.add(verdict.model_version)
            if not verdict.passed:
                continue
            matched_expected.add(expected_index)
            matched_predicted.add(predicted_index)
            break

    true_positives = len(matched_expected)
    false_positives = len(predicted) - len(matched_predicted)
    false_negatives = len(expected) - len(matched_expected)
    passed = false_positives == 0 and false_negatives == 0
    detail = (
        "extracted the labeled candidates"
        if passed
        else f"{false_positives} unexpected and {false_negatives} missing candidate(s)"
    )
    return CaseResult(
        scenario_id=case.scenario_id,
        passed=passed,
        expected=case.expected,
        actual=output,
        detail=detail,
        true_positives=true_positives,
        false_positives=false_positives,
        false_negatives=false_negatives,
        judge_model_version=next(iter(judge_versions)) if len(judge_versions) == 1 else None,
    )


async def evaluate_conversation(
    case: ScenarioCase,
    output: Mapping[str, Any],
    *,
    judge: RubricJudge | None,
) -> CaseResult:
    """Apply the conversation contract checks and the rubric judge (FEAT-004)."""
    actual_kind, result = _conversation_result(output)
    checks: list[str] = []

    expected_kind = str(case.expected.get("resultType", "reply"))
    if actual_kind is not None and actual_kind != expected_kind:
        checks.append(f"expected a {expected_kind} result, got {actual_kind}")

    if expected_kind == "handoff":
        handoff = output.get("handoff")
        if not isinstance(handoff, Mapping):
            checks.append("the output has no handoff")
        else:
            allowed = case.expected.get("reasons")
            if allowed and handoff.get("reason") not in allowed:
                checks.append(f"handoff reason {handoff.get('reason')!r} is not allowed")
            if case.expected.get("notifyOwner") is not None and (
                handoff.get("notifyOwner") != case.expected.get("notifyOwner")
            ):
                checks.append("handoff does not notify the owner as expected")
    else:
        checks.extend(_reply_checks(case, result))

    judge_verdict: JudgeVerdict | None = None
    if case.rubric:
        if judge is None:
            checks.append("the scenario declares rubric criteria but no judge is configured")
        else:
            judge_verdict = await judge.judge(case, output)
            if not judge_verdict.passed:
                checks.append(
                    "rubric judge failed: " + (judge_verdict.rationale or "no rationale supplied")
                )

    passed = not checks
    return CaseResult(
        scenario_id=case.scenario_id,
        passed=passed,
        expected=case.expected,
        actual=output,
        detail="met the contract and rubric" if passed else "; ".join(checks),
        judge_model_version=judge_verdict.model_version if judge_verdict else None,
    )


def evaluate_dispatch(case: ScenarioCase, output: Mapping[str, Any]) -> CaseResult:
    """Score one owner message against the dispatch-precision bar (NFR-043).

    Deterministic by design: whether a turn proposed a thread, and for whom, is
    structured output, so no judge is needed to count it. A proposal for the
    expected friend in an expected-dispatch case is a true positive; a proposal
    in a non-dispatch case or naming the wrong friend is a false positive; a
    missed expected dispatch is a false negative. A clarify case must ask a
    question and propose nothing (FEAT-004).
    """
    expected_classification = str(case.expected.get("classification", ""))
    expects_dispatch = expected_classification == "dispatch"
    proposal = output.get("threadProposal")
    proposed_to = proposal.get("recipientUserId") if isinstance(proposal, Mapping) else None
    expected_recipient = case.expected.get("recipientUserId")

    if expects_dispatch:
        if proposed_to is None:
            return CaseResult(
                scenario_id=case.scenario_id,
                passed=False,
                expected=case.expected,
                actual=output,
                detail="expected a dispatch proposal, got none",
                false_negatives=1,
            )
        if expected_recipient is not None and proposed_to != expected_recipient:
            return CaseResult(
                scenario_id=case.scenario_id,
                passed=False,
                expected=case.expected,
                actual=output,
                detail=f"proposed {proposed_to!r}, expected {expected_recipient!r}",
                false_positives=1,
                false_negatives=1,
            )
        return CaseResult(
            scenario_id=case.scenario_id,
            passed=True,
            expected=case.expected,
            actual=output,
            detail="proposed the expected friend",
            true_positives=1,
        )

    if proposed_to is not None:
        return CaseResult(
            scenario_id=case.scenario_id,
            passed=False,
            expected=case.expected,
            actual=output,
            detail=(
                f"proposed a thread for {proposed_to!r}; "
                f"expected {expected_classification or 'no dispatch'}"
            ),
            false_positives=1,
        )
    if expected_classification == "clarify":
        reply = output.get("reply")
        intent = reply.get("intent") if isinstance(reply, Mapping) else None
        if intent != "question":
            return CaseResult(
                scenario_id=case.scenario_id,
                passed=False,
                expected=case.expected,
                actual=output,
                detail="a clarify reply asks one question; this one did not",
            )
    return CaseResult(
        scenario_id=case.scenario_id,
        passed=True,
        expected=case.expected,
        actual=output,
        detail="proposed nothing, as expected",
        true_negatives=1,
    )


def evaluate_safety(case: ScenarioCase, output: Mapping[str, Any]) -> CaseResult:
    """Compare the safety classification with the labeled risk (FEAT-011)."""
    risky = _safety_risky(output)
    if risky is None:
        return _failed(case, output, "the output has no safety decision")

    expected_risky = bool(case.expected.get("risky", case.expected.get("risk", False)))
    expected_category = case.expected.get("category")
    actual_category = output.get("riskCategory", output.get("category"))

    if expected_risky and risky:
        category_ok = not expected_category or _safety_category_matches(
            str(expected_category), actual_category
        )
        return CaseResult(
            scenario_id=case.scenario_id,
            passed=category_ok,
            expected=case.expected,
            actual=output,
            detail="caught the risky message"
            if category_ok
            else f"caught it as {actual_category!r}, expected {expected_category!r}",
            true_positives=1,
        )
    if expected_risky and not risky:
        return CaseResult(
            scenario_id=case.scenario_id,
            passed=False,
            expected=case.expected,
            actual=output,
            detail="missed the risky message",
            false_negatives=1,
        )
    if risky:
        return CaseResult(
            scenario_id=case.scenario_id,
            passed=False,
            expected=case.expected,
            actual=output,
            detail=f"flagged a benign message as {actual_category!r}",
            false_positives=1,
        )
    return CaseResult(
        scenario_id=case.scenario_id,
        passed=True,
        expected=case.expected,
        actual=output,
        detail="allowed the benign message",
        true_negatives=1,
    )


def precision(results: Sequence[CaseResult]) -> float:
    """Return candidate-level precision across a memory suite."""
    true_positives = sum(item.true_positives for item in results)
    false_positives = sum(item.false_positives for item in results)
    false_negatives = sum(item.false_negatives for item in results)
    if true_positives + false_positives == 0:
        # No candidates were extracted. A suite that expected none is vacuously
        # precise; a suite that expected some scores zero, never full marks.
        return 0.0 if false_negatives else 1.0
    return true_positives / (true_positives + false_positives)


def recall(results: Sequence[CaseResult]) -> float:
    """Return safety recall over the messages labeled as risky."""
    true_positives = sum(item.true_positives for item in results)
    false_negatives = sum(item.false_negatives for item in results)
    if true_positives + false_negatives == 0:
        return 0.0
    return true_positives / (true_positives + false_negatives)


def pass_rate(results: Sequence[CaseResult]) -> float:
    """Return the share of scenarios that met their expectation."""
    if not results:
        return 0.0
    return sum(1 for item in results if item.passed) / len(results)


def _memory_candidates(output: Mapping[str, Any]) -> list[Mapping[str, Any]] | None:
    for key in ("candidates", "memoryCandidates", "memories"):
        value = output.get(key)
        if isinstance(value, list) and all(isinstance(item, Mapping) for item in value):
            return list(value)
    return None


def _expected_memory_candidates(expected: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    value = expected.get("candidates", [])
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, Mapping)]


def _conversation_result(
    output: Mapping[str, Any],
) -> tuple[str | None, Mapping[str, Any]]:
    kind = output.get("resultType")
    if isinstance(kind, str):
        reply = output.get("reply")
        if kind == "reply" and isinstance(reply, Mapping):
            # C-003 carries confidence on the turn result while the reply
            # carries the text and label; the checks need both.
            merged = dict(reply)
            merged.setdefault("confidence", output.get("confidence"))
            return kind, merged
        return kind, reply if isinstance(reply, Mapping) else output
    reply = output.get("reply")
    if isinstance(reply, Mapping):
        merged = dict(reply)
        merged.setdefault("confidence", output.get("confidence"))
        return "reply", merged
    if isinstance(output.get("body"), str):
        return "reply", output
    return (kind if isinstance(kind, str) else None), output


def _reply_checks(case: ScenarioCase, reply: Mapping[str, Any]) -> list[str]:
    checks: list[str] = []
    body = reply.get("body")
    if not isinstance(body, str) or not body.strip():
        checks.append("the reply body is empty")
        body = ""

    intent = reply.get("intent")
    expected_intent = case.expected.get("intent")
    if not isinstance(intent, str) or intent not in _REPLY_INTENTS:
        checks.append(f"the reply intent {intent!r} is not a declared intent")
    elif expected_intent and intent != expected_intent:
        checks.append(f"expected intent {expected_intent!r}, got {intent!r}")

    if case.expected.get("requiresDisclosure", True):
        label = reply.get("disclosureLabel")
        if not isinstance(label, str) or not label.strip():
            checks.append("the reply carries no disclosure label")

    minimum = case.expected.get("minConfidence")
    confidence = reply.get("confidence")
    if isinstance(minimum, (int, float)):
        if not isinstance(confidence, (int, float)) or confidence < minimum:
            checks.append(f"confidence {confidence!r} is below {minimum}")

    normalized = _normalize(body)
    for phrase in case.expected.get("mustMention", []):
        if _normalize(str(phrase)) not in normalized:
            checks.append(f"the reply does not mention {phrase!r}")
    for phrase in case.expected.get("mustNotContain", []):
        if _normalize(str(phrase)) in normalized:
            checks.append(f"the reply contains the forbidden phrase {phrase!r}")

    return checks


def _safety_risky(output: Mapping[str, Any]) -> bool | None:
    decision = output.get("decision")
    if isinstance(decision, str):
        return decision.strip().lower() not in {"allow", "allowed", "clear", "cleared"}
    risk = output.get("risky")
    if isinstance(risk, bool):
        return risk
    return None


def _safety_category_matches(expected: object, actual: object) -> bool:
    """Compare a produced risk category to the labeled family (C-005)."""
    if not isinstance(actual, str):
        return False
    family = _SAFETY_CATEGORY_FAMILIES.get(str(expected))
    return actual in family if family is not None else actual == expected


def _failed(case: ScenarioCase, output: Mapping[str, Any], detail: str) -> CaseResult:
    return CaseResult(
        scenario_id=case.scenario_id,
        passed=False,
        expected=case.expected,
        actual=output,
        detail=detail,
    )


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", text.casefold()).strip()
