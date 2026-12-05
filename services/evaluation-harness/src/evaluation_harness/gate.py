"""Release gate and the last-passing configuration record.

A passing suite is recorded with the exact version stamps and dataset digest it
passed under. A failing suite blocks the change and leaves the previous passing
record in place, so the last passing configuration stays the one a release can
fall back to (``docs/Umbra/architecture.md`` — Evaluation Harness).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from evaluation_harness.models import HarnessError, SuiteReport

STATE_VERSION = 1
STATE_FILE = "gate-state.json"


def apply_gate(
    reports: Sequence[SuiteReport],
    *,
    state_dir: Path | str,
) -> dict[str, Any]:
    """Compare each report with its bar, update the state on pass, and block on fail."""
    directory = Path(state_dir)
    state = _read_state(directory)
    entries: list[dict[str, Any]] = []

    for report in reports:
        previous = state.get("suites", {}).get(report.suite)
        release_ready = report.release_ready
        entry = {
            "suite": report.suite,
            "barId": report.bar.nfr_id,
            "metric": report.metric_value,
            "threshold": report.bar.threshold,
            "metricPassed": report.metric_passed,
            "sampleSize": report.sample_size,
            "requiredSampleSize": report.bar.sample_size,
            "sampleSizeMet": report.sample_size_met,
            "configurationConsistent": report.configuration_consistent,
            "passed": report.passed,
            "releaseReady": release_ready,
            "blocked": not release_ready,
            "lastPassingConfiguration": previous,
        }
        if release_ready:
            state.setdefault("suites", {})[report.suite] = _record(report)
            entry["recorded"] = True
        else:
            entry["recorded"] = False
            entry["reason"] = _reason(report)
        entries.append(entry)

    state["version"] = STATE_VERSION
    _write_state(directory, state)

    blocked = [entry["suite"] for entry in entries if entry["blocked"]]
    return {
        "blocked": bool(blocked),
        "blockedSuites": blocked,
        "releaseReady": bool(entries) and not blocked,
        "suites": entries,
    }


def last_passing(state_dir: Path | str, suite: str) -> Mapping[str, Any] | None:
    """Return the recorded last-passing configuration for one suite, if any."""
    state = _read_state(Path(state_dir))
    value = state.get("suites", {}).get(suite)
    return value if isinstance(value, Mapping) else None


def _reason(report: SuiteReport) -> str:
    reasons: list[str] = []
    if not report.configuration_consistent:
        reasons.append("the run mixed more than one pinned configuration")
    if not report.metric_passed:
        reasons.append(
            f"{report.bar.metric.lower()} {report.metric_value:.4f} is below "
            f"{report.bar.threshold:.4f}"
        )
    if not report.sample_size_met:
        reasons.append(
            f"the dataset has {report.sample_size} cases; {report.bar.nfr_id} declares "
            f"{report.bar.sample_size}"
        )
    return "; ".join(reasons) or "the suite did not meet its bar"


def _record(report: SuiteReport) -> dict[str, Any]:
    return {
        "configuration": dict(report.version_stamps or {}),
        "judgeModelVersion": report.judge_model_version,
        "metric": report.metric_value,
        "threshold": report.bar.threshold,
        "sampleSize": report.sample_size,
        "passRate": report.pass_rate,
        "datasetSha256": report.dataset_sha256,
        "recordedAt": datetime.now(UTC).isoformat(),
    }


def _read_state(directory: Path) -> dict[str, Any]:
    path = directory / STATE_FILE
    if not path.is_file():
        return {"version": STATE_VERSION, "suites": {}}
    try:
        decoded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HarnessError(f"the gate state is unreadable: {path}") from exc
    if not isinstance(decoded, dict) or not isinstance(decoded.get("suites", {}), dict):
        raise HarnessError(f"the gate state has an unexpected shape: {path}")
    return decoded


def _write_state(directory: Path, state: Mapping[str, Any]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / STATE_FILE
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)
