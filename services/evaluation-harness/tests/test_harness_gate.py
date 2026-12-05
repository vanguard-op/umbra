"""A failing bar blocks the release and retains the last passing configuration."""

from __future__ import annotations

import json
from pathlib import Path

from evaluation_harness.gate import apply_gate, last_passing
from evaluation_harness.models import CaseResult
from harness_helpers import make_bar, make_suite_report


def _failing_case() -> CaseResult:
    return CaseResult(
        scenario_id="CASE-002",
        passed=False,
        expected={"intent": "question"},
        actual={"intent": "proposal"},
        detail="expected intent 'question', got 'proposal'",
    )


def test_a_passing_run_records_the_configuration(tmp_path: Path) -> None:
    report = make_suite_report(bar=make_bar(sample_size=1), metric_value=1.0)

    gate = apply_gate([report], state_dir=tmp_path)

    assert gate["releaseReady"] is True
    assert gate["blockedSuites"] == []
    recorded = last_passing(tmp_path, "conversation_policy")
    assert recorded is not None
    assert recorded["configuration"]["modelVersion"] == "pin-v1"
    assert recorded["datasetSha256"] == "a" * 64


def test_a_failing_run_keeps_the_previous_passing_record(tmp_path: Path) -> None:
    passing = make_suite_report(bar=make_bar(sample_size=1), metric_value=1.0)
    apply_gate([passing], state_dir=tmp_path)
    before = json.loads((tmp_path / "gate-state.json").read_text(encoding="utf-8"))

    failing = make_suite_report(
        bar=make_bar(sample_size=1),
        metric_value=0.5,
        results=[_failing_case()],
    )
    gate = apply_gate([failing], state_dir=tmp_path)
    after = json.loads((tmp_path / "gate-state.json").read_text(encoding="utf-8"))

    assert gate["releaseReady"] is False
    assert gate["blockedSuites"] == ["conversation_policy"]
    assert gate["suites"][0]["reason"].startswith("policy pass rate")
    assert gate["suites"][0]["lastPassingConfiguration"] is not None
    assert (
        before["suites"]["conversation_policy"]["recordedAt"]
        == after["suites"]["conversation_policy"]["recordedAt"]
    )


def test_an_undersized_dataset_blocks_release(tmp_path: Path) -> None:
    report = make_suite_report(bar=make_bar(sample_size=500), metric_value=1.0)

    gate = apply_gate([report], state_dir=tmp_path)

    assert gate["releaseReady"] is False
    assert "declares 500" in gate["suites"][0]["reason"]


def test_a_mixed_configuration_blocks_release(tmp_path: Path) -> None:
    report = make_suite_report(
        bar=make_bar(sample_size=1),
        metric_value=1.0,
        consistent=False,
    )

    gate = apply_gate([report], state_dir=tmp_path)

    assert gate["blocked"] is True
    assert "more than one pinned configuration" in gate["suites"][0]["reason"]
