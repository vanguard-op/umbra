"""Load profiles derived from the declared NFR assumptions (docs/Umbra/nfr.md).

NFR-001 is a reply-generation load: 5,000 concurrent threads, 10 messages per
thread per hour, with p50/p95/p99 budgets of 2s/6s/12s. NFR-003 is an action
execution load: 500 actions per minute, with 3s/10s/20s budgets. The verification
rule in the same document measures both at twice the stated concurrency, so the
default scale here is 2.

The error budgets come from the availability table: NFR-008 allows 0.1% failed
core messaging and NFR-009 allows 0.5% failed delegated actions. A scenario's
error rate is the share of requested operations that failed, so a run that
cannot issue the declared load fails rather than passing on a small sample.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

SUPPORTED_SCALE = 2
"""The measurement rule's multiplier for every NFR the harness covers."""


@dataclass(frozen=True)
class LatencyBudget:
    """One operation class's declared percentiles and error budget, in seconds."""

    p50: float
    p95: float
    p99: float
    error_rate: float
    error_budget_nfr: str


@dataclass(frozen=True)
class ScenarioProfile:
    """The declared assumption one scenario reproduces."""

    key: str
    title: str
    nfrs: tuple[str, ...]
    budget: LatencyBudget
    threads: int | None = None
    messages_per_thread_per_hour: float | None = None
    actions_per_minute: float | None = None

    def workload(self, *, scale: int, duration_seconds: float) -> Workload:
        """Resolve this profile at ``scale`` for one measured window."""
        if scale < 1:
            raise ValueError("scale must be at least 1")
        if duration_seconds <= 0:
            raise ValueError("duration must be positive")

        if self.key == "nfr001":
            assert self.threads is not None
            assert self.messages_per_thread_per_hour is not None
            threads = self.threads * scale
            per_second = threads * self.messages_per_thread_per_hour / 3600.0
            planned = max(1, round(per_second * duration_seconds))
            return Workload(
                profile=self,
                scale=scale,
                duration_seconds=duration_seconds,
                concurrency=threads,
                operations_per_second=per_second,
                planned_operations=planned,
                interval_seconds=duration_seconds / planned,
                deadline_seconds=self.budget.p99 * 2,
                concurrency_unit="threads",
                operation_unit="messages",
            )

        assert self.actions_per_minute is not None
        per_second = self.actions_per_minute * scale / 60.0
        planned = max(1, round(per_second * duration_seconds))
        return Workload(
            profile=self,
            scale=scale,
            duration_seconds=duration_seconds,
            concurrency=planned,
            operations_per_second=per_second,
            planned_operations=planned,
            interval_seconds=duration_seconds / planned,
            deadline_seconds=self.budget.p99 * 2,
            concurrency_unit="actions",
            operation_unit="actions",
        )


@dataclass(frozen=True)
class Workload:
    """One scenario's resolved load for a measured window."""

    profile: ScenarioProfile
    scale: int
    duration_seconds: float
    concurrency: int
    operations_per_second: float
    planned_operations: int
    interval_seconds: float
    deadline_seconds: float
    concurrency_unit: str
    operation_unit: str

    @property
    def operations_per_hour(self) -> float:
        return self.operations_per_second * 3600.0

    @property
    def operations_per_minute(self) -> float:
        return self.operations_per_second * 60.0

    @property
    def minimum_expected_operations(self) -> int:
        """Allow a 2% scheduling shortfall before a run counts as underloaded."""
        return math.floor(self.planned_operations * 0.98)


NFR_001 = ScenarioProfile(
    key="nfr001",
    title="Shadow reply generation",
    nfrs=("NFR-001", "NFR-008"),
    budget=LatencyBudget(
        p50=2.0,
        p95=6.0,
        p99=12.0,
        error_rate=0.001,
        error_budget_nfr="NFR-008",
    ),
    threads=5_000,
    messages_per_thread_per_hour=10.0,
)

NFR_003 = ScenarioProfile(
    key="nfr003",
    title="Action execution",
    nfrs=("NFR-003", "NFR-009"),
    budget=LatencyBudget(
        p50=3.0,
        p95=10.0,
        p99=20.0,
        error_rate=0.005,
        error_budget_nfr="NFR-009",
    ),
    actions_per_minute=500.0,
)

PROFILES: dict[str, ScenarioProfile] = {
    NFR_001.key: NFR_001,
    NFR_003.key: NFR_003,
}


def parse_scenarios(value: str) -> tuple[ScenarioProfile, ...]:
    """Resolve a comma-separated scenario list, preserving the declared order."""
    requested = {part.strip().lower() for part in value.split(",") if part.strip()}
    if not requested:
        raise ValueError("at least one scenario is required")
    unknown = requested - PROFILES.keys()
    if unknown:
        raise ValueError(f"unknown scenarios: {', '.join(sorted(unknown))}")
    return tuple(PROFILES[key] for key in ("nfr001", "nfr003") if key in requested)