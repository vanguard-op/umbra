"""The load run report: metrics, sample size, failures, and environment.

The report is the artifact the release gate reads. It carries the measured
percentiles, the declared budgets, the number of operations requested and
issued, the failure classes, and the environment the run targeted. It never
carries a token, a vault reference, a message body, or an owner address.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from .metrics import ScenarioResult
from .profile import SUPPORTED_SCALE, Workload

HARNESS_VERSION = "1.0.0"


@dataclass(frozen=True)
class Environment:
    """Where the run happened and what it targeted."""

    label: str
    base_url: str
    build_version: str
    git_sha: str | None
    account_source: str
    accounts: int
    poll_interval_seconds: float
    started_at: datetime
    finished_at: datetime
    scale: int
    duration_seconds: float


@dataclass
class LoadReport:
    """One harness run."""

    run_id: str
    environment: Environment
    results: list[ScenarioResult] = field(default_factory=list)
    notes: dict[str, object] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return bool(self.results) and all(result.passed for result in self.results)

    def as_dict(self) -> dict[str, object]:
        return {
            "harness": {
                "name": "umbra-nfr-load",
                "version": HARNESS_VERSION,
                "supportedScale": SUPPORTED_SCALE,
            },
            "runId": self.run_id,
            "environment": {
                "label": self.environment.label,
                "baseUrl": self.environment.base_url,
                "buildVersion": self.environment.build_version,
                "gitSha": self.environment.git_sha,
                "accountSource": self.environment.account_source,
                "accounts": self.environment.accounts,
                "pollIntervalSeconds": self.environment.poll_interval_seconds,
                "startedAt": self.environment.started_at.isoformat(),
                "finishedAt": self.environment.finished_at.isoformat(),
                "scale": self.environment.scale,
                "durationSeconds": self.environment.duration_seconds,
            },
            "verdict": {"passed": self.passed},
            "notes": self.notes,
            "scenarios": [
                {
                    "key": result.workload.profile.key,
                    "title": result.workload.profile.title,
                    "nfrs": list(result.workload.profile.nfrs),
                    "budget": {
                        "p50": result.workload.profile.budget.p50,
                        "p95": result.workload.profile.budget.p95,
                        "p99": result.workload.profile.budget.p99,
                        "errorRate": result.workload.profile.budget.error_rate,
                        "errorBudgetNfr": result.workload.profile.budget.error_budget_nfr,
                    },
                    "load": _workload_dict(result.workload),
                    "measured": {
                        "p50": _percentile(result, 0.50),
                        "p95": _percentile(result, 0.95),
                        "p99": _percentile(result, 0.99),
                        "errorRate": result.error_rate,
                    },
                    "sampleSize": result.sample_size,
                    "attempted": result.attempted,
                    "failed": result.failed,
                    "failures": dict(result.failures),
                    "failureSamples": [asdict(item) for item in result.failure_samples],
                    "notes": result.notes,
                    "checks": [asdict(check) for check in result.checks()],
                    "passed": result.passed,
                    "startedAt": result.started_at.isoformat(),
                    "finishedAt": result.finished_at.isoformat(),
                }
                for result in self.results
            ],
        }

    def as_markdown(self) -> str:
        lines = [
            f"# Umbra staging load report — {self.run_id}",
            "",
            (
                f"**Verdict:** {'PASS' if self.passed else 'FAIL'} · "
                f"environment `{self.environment.label}` · "
                f"{self.environment.accounts:,} synthetic accounts · "
                f"scale {self.environment.scale}x · "
                f"windows {self.environment.duration_seconds:g}s"
            ),
            "",
            f"- Target: `{self.environment.base_url}`",
            f"- Build: `{self.environment.build_version}`"
            + (
                f" · commit `{self.environment.git_sha}`"
                if self.environment.git_sha
                else ""
            ),
            f"- Window: {self.environment.started_at.isoformat()} → "
            f"{self.environment.finished_at.isoformat()}",
            f"- Poll interval: {self.environment.poll_interval_seconds:g}s "
            "(latency uses server entity timestamps)",
            "",
            "| Scenario | NFRs | Sample | p50 | p95 | p99 | Error rate | Result |",
            "|---|---|---:|---:|---:|---:|---:|---|",
        ]
        for result in self.results:
            lines.append(
                "| {title} | {nfrs} | {n} | {p50} | {p95} | {p99} | {error} | {result} |".format(
                    title=result.workload.profile.title,
                    nfrs=", ".join(result.workload.profile.nfrs),
                    n=result.sample_size,
                    p50=_fmt(result, 0.50),
                    p95=_fmt(result, 0.95),
                    p99=_fmt(result, 0.99),
                    error=f"{result.error_rate:.3%}",
                    result="PASS" if result.passed else "FAIL",
                )
            )
        lines.append("")
        for result in self.results:
            lines.extend(_scenario_markdown(result))
        return "\n".join(lines) + "\n"

    def write(self, directory: Path) -> tuple[Path, Path]:
        """Write ``report.json`` and ``report.md`` with owner-only permissions."""
        directory.mkdir(parents=True, exist_ok=True)
        directory.chmod(0o700)
        json_path = directory / "report.json"
        markdown_path = directory / "report.md"
        json_path.write_text(
            json.dumps(self.as_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        markdown_path.write_text(self.as_markdown(), encoding="utf-8")
        for path in (json_path, markdown_path):
            path.chmod(0o600)
        return json_path, markdown_path


def _workload_dict(workload: Workload) -> dict[str, object]:
    return {
        "scale": workload.scale,
        "durationSeconds": workload.duration_seconds,
        "concurrency": workload.concurrency,
        "concurrencyUnit": workload.concurrency_unit,
        "plannedOperations": workload.planned_operations,
        "operationsPerSecond": workload.operations_per_second,
        "operationsPerMinute": workload.operations_per_minute,
        "operationsPerHour": workload.operations_per_hour,
        "deadlineSeconds": workload.deadline_seconds,
    }


def _percentile(result: ScenarioResult, quantile: float) -> float | None:
    return result.percentile(quantile) if result.samples else None


def _fmt(result: ScenarioResult, quantile: float) -> str:
    value = _percentile(result, quantile)
    return "—" if value is None else f"{value:.3f}s"


def _scenario_markdown(result: ScenarioResult) -> list[str]:
    budget = result.workload.profile.budget
    workload = result.workload
    lines = [
        f"### {workload.profile.key} — {workload.profile.title}",
        "",
        (
            f"- Load: {workload.concurrency:,} {workload.concurrency_unit} · "
            f"{workload.operations_per_second:.2f} ops/s · "
            f"{workload.planned_operations:,} planned · {result.attempted:,} issued"
        ),
        (
            f"- Budget: p50 ≤ {budget.p50:g}s · p95 ≤ {budget.p95:g}s · "
            f"p99 ≤ {budget.p99:g}s · {budget.error_budget_nfr} error rate ≤ "
            f"{budget.error_rate:.2%}"
        ),
        (
            f"- Measured: p50 {_fmt(result, 0.50)} · p95 {_fmt(result, 0.95)} · "
            f"p99 {_fmt(result, 0.99)} · error rate {result.error_rate:.3%} "
            f"({result.failed:,} failures of {result.scheduled:,})"
        ),
        f"- Window: {result.started_at.isoformat()} → {result.finished_at.isoformat()}",
        "",
        "| Check | Target | Measured | Result |",
        "|---|---|---|---|",
    ]
    for check in result.checks():
        lines.append(
            f"| {check.metric} | `{check.target}` | `{check.measured}` | "
            f"{'PASS' if check.passed else 'FAIL'} |"
        )
    if result.failures:
        lines.extend(["", "Failures:"])
        for reason, count in result.failures.most_common():
            lines.append(f"- `{reason}`: {count:,}")
        lines.extend(["", "Failure samples:"])
        for sample in result.failure_samples:
            detail = f" — {sample.detail}" if sample.detail else ""
            status = f" (HTTP {sample.status})" if sample.status else ""
            lines.append(f"- `{sample.reason}`{status}{detail}")
    lines.append("")
    return lines


__all__ = ["HARNESS_VERSION", "Environment", "LoadReport"]