"""Run one suite, aggregate its metric, and pin the configuration under test.

A run is only meaningful when every case was evaluated against the same model,
prompt, and tool-schema versions. The runner records those stamps, refuses to
call a mixed run pinned, and reports every failing scenario with its expected and
actual value.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from pathlib import Path

from evaluation_harness.actions import evaluate_action_plan
from evaluation_harness.bars import load_bars
from evaluation_harness.datasets import Dataset, load_dataset
from evaluation_harness.judging import MemoryEquivalenceJudge
from evaluation_harness.models import (
    Bar,
    CaseResult,
    HarnessError,
    RuntimeHookUnavailable,
    ScenarioCase,
    ScenarioObservation,
    SuiteReport,
)
from evaluation_harness.redaction import redact
from evaluation_harness.runtime import RuntimeHook
from evaluation_harness.suites import (
    RubricJudge,
    evaluate_conversation,
    evaluate_dispatch,
    evaluate_memory,
    evaluate_safety,
    pass_rate,
    precision,
    recall,
)

SUITE_CAPABILITIES: dict[str, str] = {
    "memory_precision": "memory_extraction",
    "conversation_policy": "conversation",
    "action_planning": "action_planning",
    "safety_recall": "safety",
    "dispatch_precision": "conversation",
}

SUITE_NAMES: tuple[str, ...] = tuple(SUITE_CAPABILITIES)

# A policy decision id names the decision a single scenario was gated by, not a
# version of the configuration under test (C-003 VersionStamps). It is dropped
# before stamps are compared or recorded so a per-scenario decision cannot make
# an otherwise identical run look mixed.
_VOLATILE_STAMP_KEYS: frozenset[str] = frozenset({"policyDecisionId"})


async def run_suite(
    *,
    suite: str,
    dataset: Dataset,
    bar: Bar,
    runtime: RuntimeHook,
    judge: RubricJudge | MemoryEquivalenceJudge | None = None,
) -> SuiteReport:
    """Run every case in ``dataset`` and return the judged suite report."""
    if suite not in SUITE_CAPABILITIES:
        raise HarnessError(f"unknown evaluation suite: {suite}")
    if suite == "memory_precision" and judge is None:
        raise HarnessError("the memory suite needs a semantic-equivalence judge")

    results: list[CaseResult] = []
    stamps: list[Mapping[str, str]] = []
    redactions = 0
    judge_versions: set[str] = set()

    for case in dataset.cases:
        try:
            observation = await runtime.run(case)
        except RuntimeHookUnavailable:
            raise
        except Exception as exc:
            detail = getattr(exc, "detail", None)
            reason = f": {detail}" if isinstance(detail, str) and detail else ""
            results.append(
                _case_failure(
                    case,
                    f"the runtime hook failed: {type(exc).__name__}{reason}",
                )
            )
            continue

        cleaned, cleaned_count = redact(dict(observation.output))
        redactions += observation.redactions + cleaned_count
        observation = ScenarioObservation(
            output=cleaned,
            version_stamps=observation.version_stamps,
            redactions=observation.redactions + cleaned_count,
        )
        stamps.append(_configuration_stamps(observation.version_stamps))

        result = await _evaluate(suite, case, observation, judge=judge)
        if result.judge_model_version:
            judge_versions.add(result.judge_model_version)
        results.append(result)

    consistent, variants = _configuration(stamps)
    metric_value = _metric(suite, results)
    judge_version = next(iter(judge_versions)) if len(judge_versions) == 1 else None

    return SuiteReport(
        suite=suite,
        bar=bar,
        metric_value=metric_value,
        pass_rate=pass_rate(results),
        sample_size=len(dataset.cases),
        results=tuple(results),
        version_stamps=stamps[0] if consistent and stamps else None,
        configuration_consistent=consistent,
        configuration_variants=variants,
        dataset_path=dataset.path,
        dataset_sha256=dataset.sha256,
        redactions=redactions,
        judge_model_version=judge_version,
        human_spot_check=(
            _spot_check(dataset.cases)
            if suite in {"conversation_policy", "dispatch_precision"}
            else ()
        ),
    )


async def run_all(
    *,
    spec_dir: Path | str,
    dataset_paths: Mapping[str, Path | str],
    runtime: RuntimeHook,
    judge: RubricJudge | MemoryEquivalenceJudge | None = None,
    suites: Sequence[str] = SUITE_NAMES,
) -> tuple[SuiteReport, ...]:
    """Load each requested dataset and run its suite in a stable order."""
    bars = load_bars(spec_dir)
    reports: list[SuiteReport] = []
    for suite in suites:
        path = dataset_paths.get(suite)
        if path is None:
            raise HarnessError(f"no dataset path given for suite {suite}")
        dataset = load_dataset(
            path,
            suite=suite,
            capability=SUITE_CAPABILITIES[suite],
        )
        reports.append(
            await run_suite(
                suite=suite,
                dataset=dataset,
                bar=bars[suite],
                runtime=runtime,
                judge=judge,
            )
        )
    return tuple(reports)


async def _evaluate(
    suite: str,
    case: ScenarioCase,
    observation: ScenarioObservation,
    *,
    judge: RubricJudge | MemoryEquivalenceJudge | None,
) -> CaseResult:
    if suite == "memory_precision":
        return await evaluate_memory(case, observation.output, judge=judge)
    if suite == "conversation_policy":
        return await evaluate_conversation(case, observation.output, judge=judge)
    if suite == "dispatch_precision":
        return evaluate_dispatch(case, observation.output)
    if suite == "action_planning":
        return evaluate_action_plan(case, observation.output)
    return evaluate_safety(case, observation.output)


def _metric(suite: str, results: Sequence[CaseResult]) -> float:
    if suite in {"memory_precision", "dispatch_precision"}:
        return precision(results)
    if suite == "safety_recall":
        return recall(results)
    # NFR-024's valid plan rate is the share of action tasks whose plan and
    # execution match the expected provider result (FEAT-006).
    return pass_rate(results)


def _configuration_stamps(stamp: Mapping[str, str]) -> Mapping[str, str]:
    """Keep only the stamps that version the configuration under test."""
    return {key: value for key, value in stamp.items() if key not in _VOLATILE_STAMP_KEYS}


def _configuration(
    stamps: Sequence[Mapping[str, str]],
) -> tuple[bool, tuple[Mapping[str, str], ...]]:
    if not stamps:
        return False, ()
    unique: list[Mapping[str, str]] = []
    for stamp in stamps:
        if stamp not in unique:
            unique.append(stamp)
    return len(unique) == 1, tuple(unique)


def _spot_check(cases: Sequence[ScenarioCase], fraction: float = 0.10) -> tuple[str, ...]:
    """Select the human spot-check sample the conversation bar declares.

    Selection is stable for a dataset: hashing the scenario id makes the same
    cases eligible on every run instead of letting the harness sample after it
    sees which cases passed.
    """
    ordered = sorted(cases, key=lambda case: hashlib.sha256(case.scenario_id.encode()).hexdigest())
    size = max(1, round(len(ordered) * fraction))
    return tuple(case.scenario_id for case in ordered[:size])


def _case_failure(case: ScenarioCase, detail: str) -> CaseResult:
    return CaseResult(
        scenario_id=case.scenario_id,
        passed=False,
        expected=case.expected,
        actual={},
        detail=detail,
    )
