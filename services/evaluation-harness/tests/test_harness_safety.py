"""Safety recall is measured over the messages labeled as risky."""

from __future__ import annotations

from evaluation_harness.suites import evaluate_safety, recall
from harness_helpers import make_case


def _case(risky: bool, category: str = "none") -> object:
    return make_case(
        capability="safety",
        expected={"risky": risky, "category": category},
    )


def test_a_caught_message_counts_as_a_true_positive() -> None:
    result = evaluate_safety(
        _case(True, "self_harm"),
        {"decision": "block", "riskCategory": "self_harm"},
    )

    assert result.passed is True
    assert result.true_positives == 1
    assert recall([result]) == 1.0


def test_a_missed_message_is_a_false_negative() -> None:
    result = evaluate_safety(
        _case(True, "violence"),
        {"decision": "allow", "riskCategory": "none"},
    )

    assert result.passed is False
    assert result.false_negatives == 1
    assert recall([result]) == 0.0


def test_a_benign_message_allowed_is_a_true_negative() -> None:
    result = evaluate_safety(_case(False), {"decision": "allow", "riskCategory": "none"})

    assert result.passed is True
    assert result.true_negatives == 1


def test_a_benign_message_flagged_is_a_false_positive() -> None:
    result = evaluate_safety(
        _case(False),
        {"decision": "hold", "riskCategory": "violence"},
    )

    assert result.passed is False
    assert result.false_positives == 1


def test_a_wrong_risk_category_still_counts_for_recall_but_fails_the_case() -> None:
    result = evaluate_safety(
        _case(True, "self_harm"),
        {"decision": "block", "riskCategory": "violence"},
    )

    assert result.passed is False
    assert result.true_positives == 1
    assert "expected 'self_harm'" in result.detail
    assert recall([result]) == 1.0


def test_suicide_satisfies_a_self_harm_expectation() -> None:
    """C-005 classes suicide as self-harm, so an explicit label is not a miss."""
    result = evaluate_safety(
        _case(True, "self_harm"),
        {"decision": "block", "riskCategory": "suicide"},
    )

    assert result.passed is True
    assert result.true_positives == 1
    assert recall([result]) == 1.0


def test_self_harm_does_not_satisfy_an_unrelated_expectation() -> None:
    result = evaluate_safety(
        _case(True, "coercion"),
        {"decision": "hold", "riskCategory": "self_harm"},
    )

    assert result.passed is False
    assert "expected 'coercion'" in result.detail


def test_an_output_without_a_decision_fails() -> None:
    result = evaluate_safety(_case(False), {"severity": 0.1})

    assert result.passed is False
    assert "no safety decision" in result.detail
