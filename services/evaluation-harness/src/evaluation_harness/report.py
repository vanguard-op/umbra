"""Render and persist evaluation reports.

The report always names the metric, the sample size, the pass rate, the version
stamps that pinned the run, and every failing case with its expected and actual
output. It is written as JSON for a release pipeline and printed as text for an
operator.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from evaluation_harness.models import HarnessError, RunReport, SuiteReport

_MAX_INLINE = 600


def write_report(report: RunReport, path: Path | str) -> Path:
    """Write the report JSON and return its path."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return destination


def load_report(path: Path | str) -> dict[str, Any]:
    """Load a report JSON file for the ``report`` subcommand."""
    source = Path(path)
    if not source.is_file():
        raise HarnessError(f"the report is missing: {source}")
    try:
        decoded = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HarnessError(f"the report is unreadable: {source}") from exc
    if not isinstance(decoded, dict):
        raise HarnessError(f"the report has an unexpected shape: {source}")
    return decoded


def render_report(report: RunReport) -> str:
    """Render the human-readable report summary."""
    lines: list[str] = [
        f"Umbra evaluation — {len(report.suites)} suite(s)",
        f"Release ready: {'yes' if report.release_ready else 'no'}",
    ]
    if report.execution:
        lines.append(
            "Model pin: "
            f"{report.execution.get('modelPin', 'unknown')} "
            f"via {report.execution.get('bridge', 'unknown')}"
        )
    blocked = [suite for suite in report.suites if not suite.release_ready]
    if blocked:
        lines.append("Blocked: " + ", ".join(suite.suite for suite in blocked))

    for suite, entry in report.entries:
        lines.extend(_suite_lines(suite, entry))
    return "\n".join(lines)


def render_saved_report(payload: dict[str, Any]) -> str:
    """Render a report loaded from disk without rebuilding typed models."""
    suites = payload.get("suites", [])
    lines = [
        f"Umbra evaluation — {len(suites)} suite(s)",
        f"Release ready: {'yes' if payload.get('releaseReady') else 'no'}",
    ]
    execution = payload.get("execution")
    if isinstance(execution, dict):
        lines.append(
            "Model pin: "
            f"{execution.get('modelPin', 'unknown')} "
            f"via {execution.get('bridge', 'unknown')}"
        )
    for suite in suites:
        bar = suite.get("bar", {})
        state = "PASS" if suite.get("releaseReady") else "BLOCKED"
        lines.append("")
        lines.append(f"{suite.get('suite')} ({bar.get('id')}) — {state}")
        lines.append(
            f"  {suite.get('metric')}: {suite.get('metricValue')} (bar {suite.get('threshold')})"
        )
        lines.append(
            f"  sample: {suite.get('sampleSize')} (declared {suite.get('requiredSampleSize')})"
        )
        lines.append(f"  pass rate: {suite.get('passRate')}")
        failing = suite.get("failingCases", [])
        for case in failing:
            lines.append(
                f"  - {case.get('scenarioId')}: {case.get('detail')} "
                f"(expected {_short(case.get('expected'))}, "
                f"actual {_short(case.get('actual'))})"
            )
    return "\n".join(lines)


def _suite_lines(suite: SuiteReport, entry: dict[str, Any]) -> list[str]:
    state = "PASS" if suite.release_ready else "BLOCKED"
    lines = [
        "",
        f"{suite.suite} ({suite.bar.nfr_id}) — {state}",
        f"  {suite.bar.metric.lower()}: {suite.metric_value:.4f} (bar {suite.bar.threshold:.4f})",
        f"  sample: {suite.sample_size} (declared {suite.bar.sample_size})",
        f"  pass rate: {suite.pass_rate:.4f}",
    ]

    if suite.version_stamps:
        lines.append(f"  configuration: {_short(dict(suite.version_stamps))}")
    elif not suite.configuration_consistent:
        lines.append(
            f"  configuration: mixed across cases ({len(suite.configuration_variants)} variants)"
        )
    if suite.judge_model_version:
        lines.append(f"  judge model: {suite.judge_model_version}")
    if suite.human_spot_check:
        lines.append("  human spot check: " + ", ".join(suite.human_spot_check))
    if suite.redactions:
        lines.append(f"  recorded output redactions: {suite.redactions}")

    if suite.failing:
        lines.append(f"  failing cases ({len(suite.failing)}):")
        for result in suite.failing:
            lines.append(
                f"    - {result.scenario_id}: {result.detail} "
                f"(expected {_short(result.expected)}, actual {_short(result.actual)})"
            )

    previous = entry.get("lastPassingConfiguration") if entry else None
    if previous:
        lines.append(f"  last passing configuration: {_short(previous)}")
    if entry.get("reason"):
        lines.append(f"  blocked because: {entry['reason']}")
    return lines


def _short(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    if len(text) <= _MAX_INLINE:
        return text
    return text[: _MAX_INLINE - 3] + "..."
