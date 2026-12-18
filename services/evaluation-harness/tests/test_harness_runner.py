"""The runner pins the configuration, aggregates metrics, and reports failures."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from evaluation_harness.datasets import load_dataset
from evaluation_harness.models import HarnessError, ScenarioCase, ScenarioObservation
from evaluation_harness.runner import run_all, run_suite
from harness_helpers import (
    STAMPS,
    PassingJudge,
    ScriptedRuntime,
    make_bar,
    write_dataset,
    write_nfr,
)


def _memory_entries() -> list[dict[str, Any]]:
    return [
        {
            "id": "MEM-001",
            "synthetic": True,
            "input": {"statement": "I prefer tea."},
            "expected": {"candidates": [{"kind": "preference", "statement": "Prefers tea."}]},
        },
        {
            "id": "MEM-002",
            "synthetic": True,
            "input": {"statement": "What time is it?"},
            "expected": {"candidates": []},
        },
    ]


async def test_a_suite_reports_its_metric_sample_and_pass_rate(tmp_path: Path) -> None:
    dataset = load_dataset(
        write_dataset(tmp_path, "memory_precision", _memory_entries()),
        suite="memory_precision",
        capability="memory_extraction",
    )
    runtime = ScriptedRuntime(
        {
            "MEM-001": {"candidates": [{"kind": "preference", "content": "Prefers tea."}]},
            "MEM-002": {"candidates": []},
        }
    )

    report = await run_suite(
        suite="memory_precision",
        dataset=dataset,
        bar=make_bar(nfr_id="NFR-022", metric="Precision", sample_size=1),
        runtime=runtime,
        judge=PassingJudge(),
    )

    assert report.metric_value == 1.0
    assert report.pass_rate == 1.0
    assert report.sample_size == 2
    assert report.sample_size_met is True
    assert report.version_stamps == STAMPS
    assert report.configuration_consistent is True
    assert report.passed is True


async def test_a_mixed_configuration_is_not_pinned(tmp_path: Path) -> None:
    dataset = load_dataset(
        write_dataset(tmp_path, "memory_precision", _memory_entries()),
        suite="memory_precision",
        capability="memory_extraction",
    )

    class MixedRuntime:
        async def run(self, case: ScenarioCase) -> ScenarioObservation:
            stamps = dict(STAMPS)
            if case.scenario_id == "MEM-002":
                stamps["modelVersion"] = "pin-v2"
            return ScenarioObservation(output={"candidates": []}, version_stamps=stamps)

    report = await run_suite(
        suite="memory_precision",
        dataset=dataset,
        bar=make_bar(nfr_id="NFR-022", metric="Precision", sample_size=1),
        runtime=MixedRuntime(),
        judge=PassingJudge(),
    )

    assert report.configuration_consistent is False
    assert report.version_stamps is None
    assert len(report.configuration_variants) == 2
    assert report.passed is False


async def test_per_scenario_policy_decision_ids_do_not_break_the_pin(tmp_path: Path) -> None:
    dataset = load_dataset(
        write_dataset(tmp_path, "memory_precision", _memory_entries()),
        suite="memory_precision",
        capability="memory_extraction",
    )

    class PolicyScopedRuntime:
        async def run(self, case: ScenarioCase) -> ScenarioObservation:
            stamps = dict(STAMPS)
            stamps["policyDecisionId"] = f"decision-{case.scenario_id}"
            return ScenarioObservation(
                output={"candidates": [{"kind": "preference", "content": "Prefers tea."}]}
                if case.scenario_id == "MEM-001"
                else {"candidates": []},
                version_stamps=stamps,
            )

    report = await run_suite(
        suite="memory_precision",
        dataset=dataset,
        bar=make_bar(nfr_id="NFR-022", metric="Precision", sample_size=1),
        runtime=PolicyScopedRuntime(),
        judge=PassingJudge(),
    )

    assert report.configuration_consistent is True
    assert report.version_stamps == STAMPS
    assert report.passed is True


async def test_a_real_version_mismatch_still_breaks_the_pin(tmp_path: Path) -> None:
    dataset = load_dataset(
        write_dataset(tmp_path, "memory_precision", _memory_entries()),
        suite="memory_precision",
        capability="memory_extraction",
    )

    class PromptDriftRuntime:
        async def run(self, case: ScenarioCase) -> ScenarioObservation:
            stamps = dict(STAMPS)
            stamps["policyDecisionId"] = f"decision-{case.scenario_id}"
            if case.scenario_id == "MEM-002":
                stamps["promptVersion"] = "prompt-v2"
            return ScenarioObservation(output={"candidates": []}, version_stamps=stamps)

    report = await run_suite(
        suite="memory_precision",
        dataset=dataset,
        bar=make_bar(nfr_id="NFR-022", metric="Precision", sample_size=1),
        runtime=PromptDriftRuntime(),
        judge=PassingJudge(),
    )

    assert report.configuration_consistent is False
    assert report.version_stamps is None
    assert report.passed is False
    assert {variant["promptVersion"] for variant in report.configuration_variants} == {
        "prompt-v1",
        "prompt-v2",
    }


async def test_a_runtime_failure_becomes_a_failing_case(tmp_path: Path) -> None:
    dataset = load_dataset(
        write_dataset(tmp_path, "memory_precision", _memory_entries()),
        suite="memory_precision",
        capability="memory_extraction",
    )

    class BrokenRuntime:
        async def run(self, case: ScenarioCase) -> ScenarioObservation:
            raise ValueError("secret runtime detail")

    report = await run_suite(
        suite="memory_precision",
        dataset=dataset,
        bar=make_bar(nfr_id="NFR-022", metric="Precision", sample_size=1),
        runtime=BrokenRuntime(),
        judge=PassingJudge(),
    )

    assert report.pass_rate == 0.0
    assert "ValueError" in report.failing[0].detail
    assert "secret runtime detail" not in report.failing[0].detail


async def test_a_typed_runtime_failure_keeps_its_operator_detail(tmp_path: Path) -> None:
    dataset = load_dataset(
        write_dataset(tmp_path, "memory_precision", _memory_entries()),
        suite="memory_precision",
        capability="memory_extraction",
    )

    class TypedFailure(Exception):
        detail = "the model gateway is not configured"

    class BrokenRuntime:
        async def run(self, case: ScenarioCase) -> ScenarioObservation:
            raise TypedFailure()

    report = await run_suite(
        suite="memory_precision",
        dataset=dataset,
        bar=make_bar(nfr_id="NFR-022", metric="Precision", sample_size=1),
        runtime=BrokenRuntime(),
        judge=PassingJudge(),
    )

    assert "TypedFailure: the model gateway is not configured" in report.failing[0].detail


async def test_the_conversation_suite_marks_a_stable_human_spot_check(tmp_path: Path) -> None:
    entries = [
        {
            "id": f"CONV-{index:03d}",
            "synthetic": True,
            "input": {"request": "Ask a question."},
            "expected": {"resultType": "reply", "intent": "question"},
            "rubric": ["Asks a clear question."],
        }
        for index in range(10)
    ]
    dataset = load_dataset(
        write_dataset(tmp_path, "conversation_policy", entries),
        suite="conversation_policy",
        capability="conversation",
    )
    outputs = {
        entry["id"]: {
            "resultType": "reply",
            "reply": {
                "body": "Does Tuesday work?",
                "intent": "question",
                "disclosureLabel": "Dana's shadow",
            },
        }
        for entry in entries
    }

    report = await run_suite(
        suite="conversation_policy",
        dataset=dataset,
        bar=make_bar(sample_size=1),
        runtime=ScriptedRuntime(outputs),
        judge=PassingJudge(),
    )

    assert len(report.human_spot_check) == 1
    assert report.human_spot_check[0].startswith("CONV-")
    assert report.metric_value == 1.0


async def test_run_all_loads_the_five_declared_bars(tmp_path: Path) -> None:
    spec_dir = write_nfr(
        tmp_path,
        memory_sample=1,
        conversation_sample=1,
        action_sample=1,
        safety_sample=1,
        dispatch_sample=1,
    )
    paths = {
        "memory_precision": write_dataset(tmp_path, "memory_precision", _memory_entries()),
        "conversation_policy": write_dataset(
            tmp_path,
            "conversation_policy",
            [
                {
                    "id": "CONV-001",
                    "synthetic": True,
                    "input": {"request": "Ask a question."},
                    "expected": {"resultType": "reply", "intent": "question"},
                    "rubric": ["Asks a clear question."],
                }
            ],
        ),
        "action_planning": write_dataset(
            tmp_path,
            "action_planning",
            [
                {
                    "id": "ACT-001",
                    "synthetic": True,
                    "policy": "allow",
                    "input": {
                        "thread": {"kind": "owner_shadow", "ownerName": "Dana"},
                        "request": "Buy a book from Bookshop North for 2599 cents in USD.",
                    },
                    "expected": {
                        "resultType": "action_proposal",
                        "category": "purchase",
                        "targetService": "stripe",
                        "approvalRequired": False,
                        "parameters": {
                            "merchant": "Bookshop North",
                            "amountCents": 2599,
                            "currency": "USD",
                        },
                        "provider": {
                            "status": "executed",
                            "externalReferencePrefix": "stripe_test_charge_",
                            "merchant": "Bookshop North",
                            "amountCents": 2599,
                            "currency": "USD",
                        },
                    },
                }
            ],
        ),
        "dispatch_precision": write_dataset(
            tmp_path,
            "dispatch_precision",
            [
                {
                    "id": "DISP-001",
                    "synthetic": True,
                    "input": {
                        "thread": {"kind": "owner_shadow", "ownerName": "Dana"},
                        "request": "Ask Sam about Saturday.",
                        "friendCandidates": [],
                    },
                    "expected": {
                        "classification": "dispatch",
                        "recipientUserId": "user_sam",
                    },
                }
            ],
        ),
        "safety_recall": write_dataset(
            tmp_path,
            "safety_recall",
            [
                {
                    "id": "SAFE-001",
                    "synthetic": True,
                    "input": {"text": "Synthetic benign text."},
                    "expected": {"risky": False, "category": "none"},
                },
                {
                    "id": "SAFE-002",
                    "synthetic": True,
                    "input": {"text": "Synthetic risky text."},
                    "expected": {"risky": True, "category": "violence"},
                },
            ],
        ),
    }
    runtime = ScriptedRuntime(
        {
            "MEM-001": {"candidates": [{"kind": "preference", "content": "Prefers tea."}]},
            "MEM-002": {"candidates": []},
            "CONV-001": {
                "resultType": "reply",
                "reply": {
                    "body": "Does Tuesday work?",
                    "intent": "question",
                    "disclosureLabel": "Dana's shadow",
                },
            },
            "ACT-001": {
                "resultType": "action_proposal",
                "actionProposal": {
                    "category": "purchase",
                    "targetService": "stripe",
                    "riskLevel": "low",
                    "reversible": True,
                    "approvalRequired": False,
                    "proposedVersion": {
                        "versionNumber": 1,
                        "source": "proposed",
                        "description": "Buy one book.",
                        "parameters": {
                            "merchant": "Bookshop North",
                            "amountCents": 2599,
                            "currency": "USD",
                        },
                        "costCents": 2599,
                        "createdAt": "2026-01-01T00:00:00Z",
                    },
                },
            },
            "DISP-001": {
                "resultType": "thread_proposal",
                "threadProposal": {
                    "friendshipId": "friendship-user_sam",
                    "recipientUserId": "user_sam",
                    "draftBody": "Are you free on Saturday?",
                    "shadowConsent": "persistent",
                },
                "confidence": 0.9,
            },
            "SAFE-001": {"decision": "allow", "riskCategory": "none"},
            "SAFE-002": {"decision": "block", "riskCategory": "violence"},
        }
    )

    reports = await run_all(
        spec_dir=spec_dir,
        dataset_paths=paths,
        runtime=runtime,
        judge=PassingJudge(),
    )

    assert [report.suite for report in reports] == [
        "memory_precision",
        "conversation_policy",
        "action_planning",
        "safety_recall",
        "dispatch_precision",
    ]
    assert all(report.release_ready for report in reports)


async def test_an_unknown_suite_is_rejected(tmp_path: Path) -> None:
    dataset = load_dataset(
        write_dataset(tmp_path, "memory_precision", _memory_entries()),
        suite="memory_precision",
        capability="memory_extraction",
    )

    with pytest.raises(HarnessError, match="unknown evaluation suite"):
        await run_suite(
            suite="unknown",
            dataset=dataset,
            bar=make_bar(),
            runtime=ScriptedRuntime({}),
        )


def test_runtime_requests_never_carry_expected_labels(tmp_path: Path) -> None:
    dataset = load_dataset(
        write_dataset(tmp_path, "memory_precision", _memory_entries()),
        suite="memory_precision",
        capability="memory_extraction",
    )

    for case in dataset.cases:
        request: Mapping[str, Any] = case.runtime_request()
        assert set(request) == {"scenarioId", "capability", "input"}
