"""The bars come from nfr.md, including thresholds and declared sample sizes."""

from __future__ import annotations

from pathlib import Path

import pytest
from evaluation_harness.bars import load_bars
from evaluation_harness.models import HarnessError
from harness_helpers import write_nfr


def test_bars_read_every_judged_quality_row(tmp_path: Path) -> None:
    bars = load_bars(write_nfr(tmp_path))

    assert set(bars) == {
        "memory_precision",
        "conversation_policy",
        "action_planning",
        "safety_recall",
        "dispatch_precision",
    }
    assert bars["memory_precision"].nfr_id == "NFR-022"
    assert bars["memory_precision"].threshold == 0.95
    assert bars["memory_precision"].sample_size == 12
    assert bars["conversation_policy"].metric == "Policy pass rate"
    assert bars["conversation_policy"].threshold == 0.98
    assert bars["action_planning"].nfr_id == "NFR-024"
    assert bars["action_planning"].metric == "Valid plan rate"
    assert bars["action_planning"].threshold == 0.97
    assert bars["action_planning"].sample_size == 300
    assert bars["safety_recall"].sample_size == 12
    assert bars["dispatch_precision"].nfr_id == "NFR-043"
    assert bars["dispatch_precision"].metric == "Precision"
    assert bars["dispatch_precision"].threshold == 0.90
    assert bars["dispatch_precision"].sample_size == 60


def test_a_missing_quality_row_is_reported(tmp_path: Path) -> None:
    directory = write_nfr(tmp_path)
    (directory / "nfr.md").write_text("# no table\n", encoding="utf-8")

    with pytest.raises(HarnessError, match="NFR-022 is not declared"):
        load_bars(directory)


def test_a_missing_specification_file_is_reported(tmp_path: Path) -> None:
    with pytest.raises(HarnessError, match="quality bar file is missing"):
        load_bars(tmp_path / "absent")
