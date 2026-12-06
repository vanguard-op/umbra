"""Latency samples, failure accounting, and budget evaluation.

A latency sample is measured from the product's own timestamps (the accepted
message and its delivered reply, or the approval decision and the execution
confirmation), so a slow runner clock or a polling interval cannot flatter the
result. The polling interval only bounds how late a delivered reply is observed.

Percentiles use the nearest-rank method on the sorted sample, matching how the
Phase 1 NFR gate reports a p95 so the two instruments agree.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime

from .profile import LatencyBudget, Workload

MAX_FAILURE_SAMPLES = 20
"""Cap the failure detail a report keeps; the counter still totals every failure."""


@dataclass(frozen=True)
class FailureSample:
    """One failed operation, described without content or identity."""

    reason: str
    status: int | None = None
    detail: str | None = None


@dataclass
class ScenarioResult:
    """One measured scenario: its workload, samples, failures, and verdict."""

    workload: Workload
    started_at: datetime
    finished_at: datetime
    attempted: int
    samples: list[float] = field(default_factory=list)
    failures: Counter[str] = field(default_factory=Counter)
    failure_samples: list[FailureSample] = field(default_factory=list)
    notes: dict[str, object] = field(default_factory=dict)

    def record_success(self, latency_seconds: float) -> None:
        self.samples.append(max(0.0, latency_seconds))

    def record_failure(
        self,
        reason: str,
        *,
        status: int | None = None,
        detail: str | None = None,
    ) -> None:
        self.failures[reason] += 1
        if len(self.failure_samples) < MAX_FAILURE_SAMPLES:
            self.failure_samples.append(
                FailureSample(reason=reason, status=status, detail=detail)
            )

    @property
    def failed(self) -> int:
        return sum(self.failures.values())

    @property
    def scheduled(self) -> int:
        return self.attempted + self.failed

    @property
    def error_rate(self) -> float:
        total = self.scheduled
        return (self.failed / total) if total else 1.0

    @property
    def sample_size(self) -> int:
        return len(self.samples)

    def percentile(self, quantile: float) -> float:
        """Return the nearest-rank percentile of the recorded samples."""
        if not self.samples:
            raise ValueError("no latency samples were recorded")
        if not 0.0 < quantile <= 1.0:
            raise ValueError("quantile must be in (0, 1]")
        ordered = sorted(self.samples)
        rank = max(1, math.ceil(quantile * len(ordered)))
        return ordered[rank - 1]

    def checks(self) -> list[BudgetCheck]:
        """Evaluate the declared percentiles and the error budget."""
        budget = self.workload.profile.budget
        checks: list[BudgetCheck] = []
        for label, quantile, target in (
            ("p50", 0.50, budget.p50),
            ("p95", 0.95, budget.p95),
            ("p99", 0.99, budget.p99),
        ):
            measured = self.percentile(quantile) if self.samples else None
            checks.append(
                BudgetCheck(
                    metric=f"{self.workload.profile.key} {label}",
                    anchor=self.workload.profile.nfrs[0],
                    target=f"<= {target:g}s",
                    measured=(
                        "no samples" if measured is None else f"{measured:.3f}s"
                    ),
                    passed=measured is not None and measured <= target,
                )
            )
        checks.append(
            BudgetCheck(
                metric=f"{self.workload.profile.key} error rate",
                anchor=budget.error_budget_nfr,
                target=f"<= {budget.error_rate:.2%}",
                measured=f"{self.error_rate:.3%}",
                passed=self.error_rate <= budget.error_rate,
            )
        )
        underloaded = self.attempted < self.workload.minimum_expected_operations
        checks.append(
            BudgetCheck(
                metric=f"{self.workload.profile.key} issued load",
                anchor=self.workload.profile.nfrs[0],
                target=f">= {self.workload.minimum_expected_operations}",
                measured=f"{self.attempted}",
                passed=not underloaded,
            )
        )
        wall = (self.finished_at - self.started_at).total_seconds()
        wall_limit = (
            self.workload.duration_seconds + self.workload.deadline_seconds + 5.0
        )
        checks.append(
            BudgetCheck(
                metric=f"{self.workload.profile.key} wall time",
                anchor=self.workload.profile.nfrs[0],
                target=f"<= {wall_limit:g}s",
                measured=f"{wall:.1f}s",
                passed=wall <= wall_limit,
            )
        )
        return checks

    @property
    def passed(self) -> bool:
        return all(check.passed for check in self.checks())


@dataclass(frozen=True)
class BudgetCheck:
    """One measured value against one declared target."""

    metric: str
    anchor: str
    target: str
    measured: str
    passed: bool


def evaluate(
    *,
    workload: Workload,
    started_at: datetime,
    finished_at: datetime,
    attempted: int,
    samples: list[float],
    failures: Counter[str],
    failure_samples: list[FailureSample],
    notes: dict[str, object] | None = None,
) -> ScenarioResult:
    """Assemble a scenario result from a finished driver."""
    result = ScenarioResult(
        workload=workload,
        started_at=started_at,
        finished_at=finished_at,
        attempted=attempted,
        samples=samples,
        failures=failures,
        failure_samples=failure_samples,
        notes=notes or {},
    )
    return result


def check_budget(
    budget: LatencyBudget, samples: list[float], failures: int, total: int
) -> list[BudgetCheck]:
    """Evaluate raw samples against one budget (used by the harness's own tests)."""
    if not samples:
        return [
            BudgetCheck("latency", "NFR", "samples", "none", False),
        ]
    ordered = sorted(samples)
    checks: list[BudgetCheck] = []
    for label, quantile, target in (
        ("p50", 0.50, budget.p50),
        ("p95", 0.95, budget.p95),
        ("p99", 0.99, budget.p99),
    ):
        rank = max(1, math.ceil(quantile * len(ordered)))
        measured = ordered[rank - 1]
        checks.append(
            BudgetCheck(label, "NFR", f"<= {target:g}s", f"{measured:.3f}s", measured <= target)
        )
    rate = failures / total if total else 1.0
    checks.append(
        BudgetCheck(
            "error rate",
            budget.error_budget_nfr,
            f"<= {budget.error_rate:.2%}",
            f"{rate:.3%}",
            rate <= budget.error_rate,
        )
    )
    return checks