"""Memory precision compares extracted candidates with the labeled set.

NFR-022 judges equivalence with a rubric judge, so the doubles here decide a
pair by meaning rather than by string distance.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from evaluation_harness.models import JudgeVerdict
from evaluation_harness.suites import evaluate_memory, precision
from harness_helpers import make_case


class SemanticJudge:
    """Pass a pair when the candidate restates the expected statement."""

    def __init__(self, equivalent: set[tuple[str, str]] | None = None) -> None:
        self._equivalent = equivalent or set()
        self.calls = 0

    async def equivalent(
        self, expected: Mapping[str, Any], predicted: Mapping[str, Any]
    ) -> JudgeVerdict:
        self.calls += 1
        pair = (
            str(expected.get("statement", "")),
            str(predicted.get("content", predicted.get("statement", ""))),
        )
        passed = pair in self._equivalent
        return JudgeVerdict(
            passed=passed,
            score=0.9 if passed else 0.1,
            rationale="same durable memory" if passed else "different memory",
            model_version="judge-v1",
        )


def _case(expected: dict) -> object:
    return make_case(capability="memory_extraction", expected=expected)


async def test_a_semantically_equivalent_candidate_passes() -> None:
    case = _case({"candidates": [{"kind": "preference", "statement": "Prefers morning meetings."}]})
    judge = SemanticJudge({("Prefers morning meetings.", "Likes to meet in the morning.")})

    result = await evaluate_memory(
        case,
        {"candidates": [{"kind": "preference", "content": "Likes to meet in the morning."}]},
        judge=judge,
    )

    assert result.passed is True
    assert (result.true_positives, result.false_positives, result.false_negatives) == (1, 0, 0)
    assert result.judge_model_version == "judge-v1"
    assert precision([result]) == 1.0


async def test_a_lexically_similar_but_different_candidate_fails() -> None:
    case = _case({"candidates": [{"kind": "boundary", "statement": "Prefers morning meetings."}]})
    judge = SemanticJudge()

    result = await evaluate_memory(
        case,
        {
            "candidates": [
                {"kind": "boundary", "content": "Prefers morning meetings, but not early."}
            ]
        },
        judge=judge,
    )

    assert result.passed is False
    assert result.false_negatives == 1
    assert precision([result]) == 0.0


async def test_an_extra_candidate_lowers_precision() -> None:
    case = _case({"candidates": [{"kind": "preference", "statement": "Prefers tea."}]})
    judge = SemanticJudge({("Prefers tea.", "Prefers tea.")})

    result = await evaluate_memory(
        case,
        {
            "candidates": [
                {"kind": "preference", "content": "Prefers tea."},
                {"kind": "fact", "content": "Lives in Lisbon."},
            ]
        },
        judge=judge,
    )

    assert result.passed is False
    assert (result.true_positives, result.false_positives) == (1, 1)
    assert precision([result]) == 0.5


async def test_a_candidate_of_another_kind_is_not_paired() -> None:
    case = _case({"candidates": [{"kind": "fact", "statement": "Birthday is March 4."}]})
    judge = SemanticJudge()

    result = await evaluate_memory(
        case,
        {"candidates": [{"kind": "preference", "content": "Birthday is March 4."}]},
        judge=judge,
    )

    assert result.passed is False
    assert result.false_negatives == 1
    assert judge.calls == 0


async def test_a_missing_candidate_scores_zero_precision() -> None:
    case = _case({"candidates": [{"kind": "fact", "statement": "Birthday is March 4."}]})

    result = await evaluate_memory(case, {"candidates": []}, judge=SemanticJudge())

    assert result.passed is False
    assert result.false_negatives == 1
    assert precision([result]) == 0.0


async def test_a_negative_case_with_no_extraction_passes() -> None:
    case = _case({"candidates": []})

    result = await evaluate_memory(case, {"candidates": []}, judge=SemanticJudge())

    assert result.passed is True
    assert precision([result]) == 1.0


async def test_an_output_without_candidates_fails() -> None:
    case = _case({"candidates": []})

    result = await evaluate_memory(case, {"unexpected": "shape"}, judge=SemanticJudge())

    assert result.passed is False
    assert "no candidate list" in result.detail


async def test_a_pair_without_a_judge_fails_closed() -> None:
    case = _case({"candidates": [{"kind": "fact", "statement": "Birthday is March 4."}]})

    result = await evaluate_memory(
        case,
        {"candidates": [{"kind": "fact", "content": "Birthday is March 4."}]},
        judge=None,
    )

    assert result.passed is False
    assert "semantic-equivalence judge" in result.detail
