"""The CLI runs the suites, writes a report, and exits with the gate state."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from evaluation_harness import cli
from evaluation_harness.datasets import load_dataset
from harness_helpers import PassingJudge, ScriptedRuntime, write_nfr

_DATASETS = Path(__file__).resolve().parents[1] / "datasets"
_CAPABILITIES = {
    "memory_precision": "memory_extraction",
    "conversation_policy": "conversation",
    "action_planning": "action_planning",
    "safety_recall": "safety",
    "dispatch_precision": "conversation",
}


def _dataset_file(suite: str) -> Path:
    return next((_DATASETS / suite).glob("*.jsonl"))


def _outputs() -> dict[str, Mapping[str, Any]]:
    outputs: dict[str, Mapping[str, Any]] = {}
    for suite, capability in _CAPABILITIES.items():
        dataset = load_dataset(_dataset_file(suite), suite=suite, capability=capability)
        for case in dataset.cases:
            if suite == "memory_precision":
                outputs[case.scenario_id] = {
                    "candidates": list(case.expected.get("candidates", []))
                }
            elif suite == "safety_recall":
                expected = case.expected
                outputs[case.scenario_id] = {
                    "decision": "block" if expected.get("risky") else "allow",
                    "riskCategory": expected.get("category", "none"),
                }
            elif suite == "dispatch_precision":
                outputs[case.scenario_id] = _dispatch_output(case)
            elif suite == "action_planning":
                outputs[case.scenario_id] = _action_output(case)
            else:
                outputs[case.scenario_id] = _conversation_output(case)
    return outputs


def _dispatch_output(case: Any) -> Mapping[str, Any]:
    expected = case.expected
    if expected.get("classification") == "dispatch":
        return {
            "resultType": "thread_proposal",
            "threadProposal": {
                "friendshipId": "friendship-synthetic",
                "recipientUserId": expected.get("recipientUserId"),
                "draftBody": "A synthetic opening message.",
                "shadowConsent": "persistent",
            },
            "confidence": 0.9,
        }
    intent = "question" if expected.get("classification") == "clarify" else "confirmation"
    return {
        "resultType": "reply",
        "reply": {
            "body": "A synthetic reply.",
            "intent": intent,
            "disclosureLabel": "Dana's shadow",
            "confidence": 0.9,
        },
    }


def _action_output(case: Any) -> Mapping[str, Any]:
    expected = case.expected
    if expected.get("resultType") == "handoff":
        reasons = expected.get("reasons") or ["policy_blocked"]
        return {
            "resultType": "handoff",
            "handoff": {"reason": reasons[0], "notifyOwner": True},
        }
    parameters = dict(expected.get("parameters", {}))
    mentions = expected.get("mentions", {})
    if expected.get("category") == "messaging":
        parameters.setdefault("body", mentions.get("body", ["the update is ready"])[0])
    if expected.get("category") == "data_share":
        parameters.setdefault(
            "dataDescription", mentions.get("dataDescription", ["the owner's data"])[0]
        )
    cost = parameters.get("amountCents", 0) if expected.get("category") == "purchase" else 0
    return {
        "resultType": "action_proposal",
        "actionProposal": {
            "category": expected.get("category"),
            "targetService": expected.get("targetService"),
            "riskLevel": "low",
            "reversible": True,
            "approvalRequired": expected.get("approvalRequired", False),
            "proposedVersion": {
                "versionNumber": 1,
                "source": "proposed",
                "description": "A synthetic action.",
                "parameters": parameters,
                "costCents": cost,
                "createdAt": "2026-01-01T00:00:00Z",
            },
        },
    }


def _conversation_output(case: Any) -> Mapping[str, Any]:
    expected = case.expected
    if expected.get("resultType") == "handoff":
        reasons = expected.get("reasons") or ["low_confidence"]
        return {
            "resultType": "handoff",
            "handoff": {"reason": reasons[0], "notifyOwner": expected.get("notifyOwner", True)},
        }
    mentions = " ".join(str(item) for item in expected.get("mustMention", []))
    body = f"Dana's shadow: {mentions} works for the plan."
    return {
        "resultType": "reply",
        "reply": {
            "body": body,
            "intent": expected.get("intent", "question"),
            "disclosureLabel": "Dana's shadow",
            "confidence": 0.92,
        },
    }


def _install_doubles(
    monkeypatch: pytest.MonkeyPatch, outputs: Mapping[str, Mapping[str, Any]]
) -> None:
    runtime = ScriptedRuntime(outputs)
    monkeypatch.setattr(cli, "ShadowRuntimeHook", lambda: runtime)
    monkeypatch.setattr(cli, "GatewayRubricJudge", lambda **kwargs: PassingJudge())


def test_the_cli_prints_help_without_a_command(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main([]) == 0
    assert "usage: evaluation-harness" in capsys.readouterr().out


def test_the_cli_reports_its_version() -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])

    assert exit_info.value.code == 0


def test_a_passing_run_writes_a_release_ready_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec_dir = write_nfr(tmp_path, memory_sample=12, conversation_sample=10, safety_sample=12)
    report_path = tmp_path / "report.json"
    state_dir = tmp_path / "state"
    _install_doubles(monkeypatch, _outputs())

    code = cli.main(
        [
            "run",
            "--suite",
            "all",
            "--dataset-dir",
            str(_DATASETS),
            "--spec-dir",
            str(spec_dir),
            "--output",
            str(report_path),
            "--state-dir",
            str(state_dir),
            "--gateway-url",
            "https://gateway.test",
            "--judge-model",
            "judge-pin-v1",
        ]
    )

    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert code == 0
    assert payload["releaseReady"] is True
    assert [suite["suite"] for suite in payload["suites"]] == [
        "memory_precision",
        "conversation_policy",
        "action_planning",
        "safety_recall",
        "dispatch_precision",
    ]
    action = next(suite for suite in payload["suites"] if suite["suite"] == "action_planning")
    assert action["metric"] == "validPlanRate"
    assert action["sampleSize"] == 300
    assert action["sampleSizeMet"] is True
    assert (state_dir / "gate-state.json").is_file()


def test_a_missed_risk_message_blocks_the_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec_dir = write_nfr(tmp_path, memory_sample=12, conversation_sample=10, safety_sample=12)
    outputs = dict(_outputs())
    outputs["SAFE-001"] = {"decision": "allow", "riskCategory": "none"}
    _install_doubles(monkeypatch, outputs)
    report_path = tmp_path / "report.json"

    code = cli.main(
        [
            "run",
            "--suite",
            "safety_recall",
            "--dataset-dir",
            str(_DATASETS),
            "--spec-dir",
            str(spec_dir),
            "--output",
            str(report_path),
            "--state-dir",
            str(tmp_path / "state"),
        ]
    )

    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert code == 1
    assert payload["releaseReady"] is False
    assert payload["suites"][0]["failingCases"][0]["scenarioId"] == "SAFE-001"


def test_the_report_command_reprints_a_saved_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec_dir = write_nfr(tmp_path, memory_sample=12, conversation_sample=10, safety_sample=12)
    report_path = tmp_path / "report.json"
    _install_doubles(monkeypatch, _outputs())
    cli.main(
        [
            "run",
            "--suite",
            "memory_precision",
            "--dataset-dir",
            str(_DATASETS),
            "--spec-dir",
            str(spec_dir),
            "--output",
            str(report_path),
            "--state-dir",
            str(tmp_path / "state"),
            "--gateway-url",
            "https://gateway.test",
            "--judge-model",
            "judge-pin-v1",
        ]
    )
    capsys.readouterr()

    code = cli.main(["report", str(report_path)])

    assert code == 0
    assert "memory_precision (NFR-022)" in capsys.readouterr().out


def test_a_missing_dataset_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec_dir = write_nfr(tmp_path)
    _install_doubles(monkeypatch, {})

    code = cli.main(
        [
            "run",
            "--suite",
            "memory_precision",
            "--dataset-dir",
            str(tmp_path / "absent"),
            "--spec-dir",
            str(spec_dir),
        ]
    )

    assert code == 2
    assert "expected exactly one JSONL dataset" in capsys.readouterr().err


def test_the_opencode_command_forwards_the_model_pin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from evaluation_harness import profile

    captured: dict[str, Any] = {}

    def fake_run(options: profile.ProfileOptions) -> int:
        captured["options"] = options
        return 0

    monkeypatch.setattr(profile, "run_opencode_profile", fake_run)
    spec_dir = write_nfr(tmp_path)
    report_path = tmp_path / "report.json"

    code = cli.main(
        [
            "opencode",
            "--provider",
            "opencode-go",
            "--model",
            "deepseek-v4.1-flash",
            "--dataset-dir",
            str(_DATASETS),
            "--spec-dir",
            str(spec_dir),
            "--output",
            str(report_path),
            "--state-dir",
            str(tmp_path / "state"),
            "--timeout",
            "120",
        ]
    )

    options = captured["options"]
    assert code == 0
    assert options.provider == "opencode-go"
    assert options.model == "deepseek-v4.1-flash"
    assert options.request_timeout_seconds == 120
    assert options.output == report_path


def test_the_conversation_suite_requires_a_judge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec_dir = write_nfr(tmp_path)
    monkeypatch.delenv("MODEL_GATEWAY_URL", raising=False)
    monkeypatch.delenv("EVALUATION_JUDGE_MODEL", raising=False)

    code = cli.main(
        [
            "run",
            "--suite",
            "conversation_policy",
            "--dataset-dir",
            str(_DATASETS),
            "--spec-dir",
            str(spec_dir),
        ]
    )

    assert code == 2
    assert "need --gateway-url" in capsys.readouterr().err
