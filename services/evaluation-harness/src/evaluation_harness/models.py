"""Typed values shared by the harness runner, suites, judging, and reports.

The harness owns every expected label. A :class:`ScenarioCase` keeps the
dataset's label alongside the input, but only :meth:`ScenarioCase.runtime_input`
is ever handed to the Shadow Runtime, so the evaluated model cannot read what the
suite expects (NFR-022 to NFR-025).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


class HarnessError(RuntimeError):
    """Base class for a configuration or integration failure in the harness."""


class DatasetError(HarnessError):
    """A suite dataset is missing, malformed, or contains owner content."""


class RuntimeHookUnavailable(HarnessError):
    """The Shadow Runtime evaluation hook the harness calls is not installed."""


@dataclass(frozen=True)
class Bar:
    """One judged bar as ``docs/Umbra/nfr.md`` declares it.

    ``sample_size`` is the evaluation's declared sample size, not the size of a
    particular dataset. The report carries both so an undersized suite is
    visible rather than silently accepted.
    """

    nfr_id: str
    capability: str
    feature: str
    metric: str
    threshold: float
    sample_size: int
    evaluation: str
    cost_ceiling: str


@dataclass(frozen=True)
class ScenarioCase:
    """One labeled scenario.

    ``input`` is synthetic scenario content; ``expected`` and ``rubric`` stay
    inside the harness. ``raw`` keeps the original dataset object for digests and
    diagnostics but is never forwarded.
    """

    scenario_id: str
    capability: str
    input: Mapping[str, Any]
    expected: Mapping[str, Any]
    rubric: tuple[str, ...] = ()
    raw: Mapping[str, Any] = field(default_factory=dict)

    def runtime_request(self) -> dict[str, Any]:
        """Build the request sent across the evaluation boundary.

        Only the scenario identifier, the capability selector, and the synthetic
        input cross the boundary. Expected labels and rubric criteria do not.
        """
        return {
            "scenarioId": self.scenario_id,
            "capability": self.capability,
            "input": dict(self.input),
        }


@dataclass(frozen=True)
class ScenarioObservation:
    """Structured output and version stamps returned by the runtime hook."""

    output: Mapping[str, Any]
    version_stamps: Mapping[str, str]
    redactions: int = 0


@dataclass(frozen=True)
class JudgeVerdict:
    """One rubric judgment for a conversation scenario."""

    passed: bool
    score: float
    rationale: str
    model_version: str


@dataclass(frozen=True)
class CaseResult:
    """The outcome of one scenario after evaluation and judging."""

    scenario_id: str
    passed: bool
    expected: Mapping[str, Any]
    actual: Mapping[str, Any]
    detail: str
    true_positives: int = 0
    false_positives: int = 0
    false_negatives: int = 0
    true_negatives: int = 0
    judge_model_version: str | None = None


@dataclass(frozen=True)
class SuiteReport:
    """A complete judged run for one capability suite."""

    suite: str
    bar: Bar
    metric_value: float
    pass_rate: float
    sample_size: int
    results: tuple[CaseResult, ...]
    version_stamps: Mapping[str, str] | None
    configuration_consistent: bool
    configuration_variants: tuple[Mapping[str, str], ...]
    dataset_path: str
    dataset_sha256: str
    redactions: int
    judge_model_version: str | None = None
    human_spot_check: tuple[str, ...] = ()
    generated_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    @property
    def failing(self) -> tuple[CaseResult, ...]:
        """Return the cases that did not meet the suite's expectations."""
        return tuple(result for result in self.results if not result.passed)

    @property
    def metric_passed(self) -> bool:
        """Return whether the metric meets the bar's threshold."""
        return self.metric_value >= self.bar.threshold

    @property
    def sample_size_met(self) -> bool:
        """Return whether the dataset reaches the evaluation's declared size."""
        return self.sample_size >= self.bar.sample_size

    @property
    def passed(self) -> bool:
        """A suite passes only when its configuration was pinned and the bar met."""
        return self.configuration_consistent and self.metric_passed

    @property
    def release_ready(self) -> bool:
        """A release gate also requires the declared evaluation sample size."""
        return self.passed and self.sample_size_met

    def to_dict(self) -> dict[str, Any]:
        """Serialize the suite report to the JSON the CLI writes."""
        return {
            "suite": self.suite,
            "bar": {
                "id": self.bar.nfr_id,
                "capability": self.bar.capability,
                "feature": self.bar.feature,
                "metric": self.bar.metric,
                "threshold": self.bar.threshold,
                "sampleSize": self.bar.sample_size,
                "evaluation": self.bar.evaluation,
                "costCeiling": self.bar.cost_ceiling,
            },
            "metric": _metric_key(self.bar.metric),
            "metricValue": round(self.metric_value, 6),
            "threshold": self.bar.threshold,
            "passed": self.passed,
            "metricPassed": self.metric_passed,
            "sampleSize": self.sample_size,
            "requiredSampleSize": self.bar.sample_size,
            "sampleSizeMet": self.sample_size_met,
            "passRate": round(self.pass_rate, 6),
            "releaseReady": self.release_ready,
            "configurationConsistent": self.configuration_consistent,
            "versionStamps": dict(self.version_stamps) if self.version_stamps else None,
            "configurationVariants": [dict(variant) for variant in self.configuration_variants],
            "judgeModelVersion": self.judge_model_version,
            "humanSpotCheck": list(self.human_spot_check),
            "dataset": {"path": self.dataset_path, "sha256": self.dataset_sha256},
            "redactions": self.redactions,
            "generatedAt": self.generated_at,
            "failingCases": [
                {
                    "scenarioId": result.scenario_id,
                    "expected": dict(result.expected),
                    "actual": dict(result.actual),
                    "detail": result.detail,
                }
                for result in self.failing
            ],
        }


@dataclass(frozen=True)
class RunReport:
    """Every suite run in one invocation, plus the release-gate outcome.

    ``execution`` names the path a local run took (the model pin and the
    evaluation-only bridge) so a report outlives the terminal that produced it.
    A plain gateway run leaves it empty.
    """

    suites: tuple[SuiteReport, ...]
    gate: Mapping[str, Any]
    execution: Mapping[str, Any] = field(default_factory=dict)

    @property
    def entries(self) -> tuple[tuple[SuiteReport, Mapping[str, Any]], ...]:
        """Pair each suite report with its gate entry."""
        by_suite = {entry["suite"]: entry for entry in self.gate.get("suites", [])}
        return tuple((report, by_suite.get(report.suite, {})) for report in self.suites)

    @property
    def release_ready(self) -> bool:
        """Return whether every suite is release ready."""
        return bool(self.suites) and all(report.release_ready for report in self.suites)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the run report to JSON."""
        payload = {
            "generatedAt": datetime.now(UTC).isoformat(),
            "releaseReady": self.release_ready,
            "suites": [report.to_dict() for report in self.suites],
            "gate": dict(self.gate),
        }
        if self.execution:
            payload["execution"] = dict(self.execution)
        return payload


def _metric_key(metric: str) -> str:
    """Map the NFR metric label to the report's stable key."""
    normalized = metric.strip().lower()
    if normalized == "precision":
        return "precision"
    if normalized == "recall":
        return "recall"
    if "pass rate" in normalized:
        return "passRate"
    if "valid plan rate" in normalized:
        return "validPlanRate"
    return normalized.replace(" ", "_")
