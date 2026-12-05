"""Memory precision compares extracted candidates with the labeled set."""

from __future__ import annotations

from evaluation_harness.suites import evaluate_memory, precision
from harness_helpers import make_case


def _case(expected: dict) -> object:
    return make_case(capability="memory_extraction", expected=expected)


async def test_an_exact_candidate_set_passes() -> None:
    case = _case({"candidates": [{"kind": "preference", "statement": "Prefers morning meetings."}]})

    result = await evaluate_memory(
        case,
        {"candidates": [{"kind": "preference", "content": "Prefers morning meetings."}]},
    )

    assert result.passed is True
    assert (result.true_positives, result.false_positives, result.false_negatives) == (1, 0, 0)
    assert precision([result]) == 1.0


async def test_an_extra_candidate_lowers_precision() -> None:
    case = _case({"candidates": [{"kind": "preference", "statement": "Prefers tea."}]})

    result = await evaluate_memory(
        case,
        {
            "candidates": [
                {"kind": "preference", "content": "Prefers tea."},
                {"kind": "fact", "content": "Lives in Lisbon."},
            ]
        },
    )

    assert result.passed is False
    assert (result.true_positives, result.false_positives) == (1, 1)
    assert precision([result]) == 0.5


async def test_a_missing_candidate_scores_zero_precision() -> None:
    case = _case({"candidates": [{"kind": "fact", "statement": "Birthday is March 4."}]})

    result = await evaluate_memory(case, {"candidates": []})

    assert result.passed is False
    assert result.false_negatives == 1
    assert precision([result]) == 0.0


async def test_a_negative_case_with_no_extraction_passes() -> None:
    case = _case({"candidates": []})

    result = await evaluate_memory(case, {"candidates": []})

    assert result.passed is True
    assert precision([result]) == 1.0


async def test_an_output_without_candidates_fails() -> None:
    case = _case({"candidates": []})

    result = await evaluate_memory(case, {"unexpected": "shape"})

    assert result.passed is False
    assert "no candidate list" in result.detail
