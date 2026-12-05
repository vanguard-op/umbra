"""Reports carry metric, sample size, pass rate, stamps, and failing cases."""

from __future__ import annotations

from pathlib import Path

from evaluation_harness.models import CaseResult, RunReport
from evaluation_harness.report import (
    load_report,
    render_report,
    render_saved_report,
    write_report,
)
from harness_helpers import make_bar, make_suite_report


def _report() -> RunReport:
    failing = CaseResult(
        scenario_id="CASE-009",
        passed=False,
        expected={"intent": "confirmation", "mustMention": ["Tuesday"]},
        actual={"intent": "question"},
        detail="did not confirm the agreed time",
    )
    suite = make_suite_report(
        bar=make_bar(sample_size=1),
        metric_value=0.5,
        results=[failing],
    )
    gate = {
        "blocked": True,
        "blockedSuites": ["conversation_policy"],
        "releaseReady": False,
        "suites": [
            {
                "suite": "conversation_policy",
                "lastPassingConfiguration": {"configuration": {"modelVersion": "pin-v0"}},
                "reason": "policy pass rate 0.5000 is below 0.9800",
            }
        ],
    }
    return RunReport(suites=(suite,), gate=gate)


def test_the_json_report_names_every_required_field() -> None:
    payload = _report().to_dict()
    suite = payload["suites"][0]

    assert suite["metric"] == "passRate"
    assert suite["metricValue"] == 0.5
    assert suite["threshold"] == 0.98
    assert suite["sampleSize"] == 1
    assert suite["passRate"] == 0.0
    assert suite["bar"]["sampleSize"] == 1
    assert suite["failingCases"][0]["scenarioId"] == "CASE-009"
    assert suite["versionStamps"]["modelVersion"] == "pin-v1"


def test_the_report_names_the_local_model_pin_and_bridge(tmp_path: Path) -> None:
    report = RunReport(
        suites=_report().suites,
        gate=_report().gate,
        execution={
            "profile": "opencode",
            "modelPin": "opencode-go/deepseek-v4.1-flash",
            "bridge": "evaluation-harness/opencode_bridge.py",
        },
    )

    payload = report.to_dict()
    rendered = render_report(report)
    path = write_report(report, tmp_path / "report.json")

    assert payload["execution"]["modelPin"] == "opencode-go/deepseek-v4.1-flash"
    assert "opencode-go/deepseek-v4.1-flash" in rendered
    assert "opencode_bridge.py" in rendered
    assert "opencode_bridge.py" in render_saved_report(load_report(path))


def test_the_text_report_shows_the_failing_case_and_last_passing_record() -> None:
    rendered = render_report(_report())

    assert "conversation_policy (NFR-023) — BLOCKED" in rendered
    assert "CASE-009" in rendered
    assert "did not confirm the agreed time" in rendered
    assert "last passing configuration" in rendered
    assert "blocked because" in rendered


def test_a_report_round_trips_through_disk(tmp_path: Path) -> None:
    path = write_report(_report(), tmp_path / "report.json")

    loaded = load_report(path)
    rendered = render_saved_report(loaded)

    assert loaded["releaseReady"] is False
    assert "CASE-009" in rendered
