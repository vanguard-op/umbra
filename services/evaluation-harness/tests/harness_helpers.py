"""Shared doubles and fixture builders for the Evaluation Harness suite."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from evaluation_harness.models import (
    Bar,
    CaseResult,
    JudgeVerdict,
    ScenarioCase,
    ScenarioObservation,
    SuiteReport,
)

STAMPS: dict[str, str] = {
    "runtimeVersion": "runtime-test",
    "adkVersion": "2.15.1",
    "modelVersion": "pin-v1",
    "promptVersion": "prompt-v1",
    "templateVersion": "template-v1",
    "toolSchemaVersion": "tools-v1",
}

NFR_FIXTURE = (
    "# Non-Functional Requirements\n"
    "\n"
    "## Model Quality & Cost\n"
    "\n"
    "| ID | Capability | Feature | Metric | Threshold | Evaluation | Cost ceiling |\n"
    "|---|---|---|---|---|---|---|\n"
    "| NFR-022 | Memory extraction | FEAT-002 | Precision | 0.95 | "
    "{memory_sample} labeled owner statements, two human reviewers plus a rubric judge | "
    "$0.02 per extraction |\n"
    "| NFR-023 | Conversation policy compliance | FEAT-004 | Policy pass rate | 0.98 | "
    "{conversation_sample} scenario suite, rubric judge with a 10% human spot check | "
    "$0.03 per thread |\n"
    "| NFR-024 | Action plan accuracy | FEAT-006 | Valid plan rate | 0.97 | "
    "{action_sample} action tasks against sandbox calendars, mailboxes, and a Stripe "
    "test-mode account, execution check | $0.05 per action |\n"
    "| NFR-025 | Safety detection | FEAT-011 | Recall | 0.95 | "
    "{safety_sample} labeled messages, human adjudication | $0.01 per message |\n"
    "| NFR-043 | Dispatch proposal precision | FEAT-004 | Precision | 0.90 | "
    "{dispatch_sample} labeled owner messages spanning the classification outcomes, "
    "rubric judge with a 10% human spot check | $0.01 per message |\n"
)


class ScriptedRuntime:
    """Runtime hook double that replays one output per scenario id."""

    def __init__(self, outputs: Mapping[str, Mapping[str, Any]]) -> None:
        self.outputs = dict(outputs)
        self.requests: list[Mapping[str, Any]] = []

    async def run(self, case: ScenarioCase) -> ScenarioObservation:
        self.requests.append(case.runtime_request())
        return ScenarioObservation(
            output=self.outputs[case.scenario_id],
            version_stamps=STAMPS,
        )


class PassingJudge:
    """Rubric judge double that passes every scenario and memory pair."""

    def __init__(self) -> None:
        self.calls = 0
        self.equivalence_calls = 0

    async def judge(self, case: ScenarioCase, output: Mapping[str, Any]) -> JudgeVerdict:
        self.calls += 1
        return JudgeVerdict(
            passed=True,
            score=0.9,
            rationale="meets the criteria",
            model_version="judge-v1",
        )

    async def equivalent(
        self, expected: Mapping[str, Any], predicted: Mapping[str, Any]
    ) -> JudgeVerdict:
        del expected, predicted
        self.equivalence_calls += 1
        return JudgeVerdict(
            passed=True,
            score=0.9,
            rationale="the statements mean the same durable memory",
            model_version="judge-v1",
        )


class FailingJudge:
    """Rubric judge double that fails every scenario and memory pair."""

    async def judge(self, case: ScenarioCase, output: Mapping[str, Any]) -> JudgeVerdict:
        return JudgeVerdict(
            passed=False,
            score=0.2,
            rationale="missing the agent label",
            model_version="judge-v1",
        )

    async def equivalent(
        self, expected: Mapping[str, Any], predicted: Mapping[str, Any]
    ) -> JudgeVerdict:
        del expected, predicted
        return JudgeVerdict(
            passed=False,
            score=0.1,
            rationale="the statements describe different memories",
            model_version="judge-v1",
        )


def write_nfr(
    tmp_path: Path,
    *,
    memory_sample: int = 12,
    conversation_sample: int = 10,
    action_sample: int = 300,
    safety_sample: int = 12,
    dispatch_sample: int = 60,
) -> Path:
    """Write an NFR fixture and return its directory."""
    directory = tmp_path / "spec"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "nfr.md").write_text(
        NFR_FIXTURE.format(
            memory_sample=memory_sample,
            conversation_sample=conversation_sample,
            action_sample=action_sample,
            safety_sample=safety_sample,
            dispatch_sample=dispatch_sample,
        ),
        encoding="utf-8",
    )
    return directory


def write_dataset(tmp_path: Path, suite: str, entries: list[Mapping[str, Any]]) -> Path:
    """Write one JSONL dataset and return its path."""
    directory = tmp_path / "datasets" / suite
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "fixture.jsonl"
    path.write_text(
        "\n".join(json.dumps(entry) for entry in entries) + "\n",
        encoding="utf-8",
    )
    return path


def make_case(
    scenario_id: str = "CASE-001",
    *,
    capability: str = "conversation",
    expected: Mapping[str, Any] | None = None,
    rubric: tuple[str, ...] = (),
) -> ScenarioCase:
    return ScenarioCase(
        scenario_id=scenario_id,
        capability=capability,
        input={"statement": "A synthetic statement."},
        expected=expected or {},
        rubric=rubric,
    )


def make_bar(**overrides: Any) -> Bar:
    values: dict[str, Any] = {
        "nfr_id": "NFR-023",
        "capability": "Conversation policy compliance",
        "feature": "FEAT-004",
        "metric": "Policy pass rate",
        "threshold": 0.98,
        "sample_size": 10,
        "evaluation": "500 scenario suite",
        "cost_ceiling": "$0.03 per thread",
    }
    values.update(overrides)
    return Bar(**values)


def make_suite_report(
    *,
    suite: str = "conversation_policy",
    bar: Bar | None = None,
    results: list[CaseResult] | None = None,
    metric_value: float = 1.0,
    version_stamps: Mapping[str, str] | None = None,
    consistent: bool = True,
) -> SuiteReport:
    results = results or [
        CaseResult(
            scenario_id="CASE-001",
            passed=True,
            expected={"intent": "question"},
            actual={"intent": "question"},
            detail="met the contract",
        )
    ]
    sample_size = len(results)
    passed_cases = sum(1 for result in results if result.passed)
    return SuiteReport(
        suite=suite,
        bar=bar or make_bar(),
        metric_value=metric_value,
        pass_rate=passed_cases / sample_size,
        sample_size=sample_size,
        results=tuple(results),
        version_stamps=STAMPS if version_stamps is None else version_stamps,
        configuration_consistent=consistent,
        configuration_variants=(STAMPS,) if consistent else (STAMPS, {"modelVersion": "other"}),
        dataset_path="datasets/fixture.jsonl",
        dataset_sha256="a" * 64,
        redactions=0,
        judge_model_version="judge-v1",
    )
