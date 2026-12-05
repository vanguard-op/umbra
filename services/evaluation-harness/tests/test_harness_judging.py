"""The rubric judge composes C-004 input and turns a label into a verdict."""

from __future__ import annotations

import json
from typing import Any

import pytest
from evaluation_harness import judging
from evaluation_harness.judging import GatewayRubricJudge
from evaluation_harness.models import HarnessError
from harness_helpers import make_case


class _Response:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self) -> bytes:
        return self._payload


def _payload(label: str, score: float = 0.9) -> dict[str, Any]:
    return {
        "capability": "classification",
        "modelVersion": "judge-resolved-v1",
        "output": {"kind": "classification", "label": label, "score": score},
        "usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
        "cost": {"currency": "USD", "amountMicros": 1},
        "latencyMs": 1,
    }


async def test_a_pass_label_becomes_a_passing_verdict(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[dict[str, Any]] = []

    def urlopen(request: Any, timeout: float) -> _Response:
        captured.append(json.loads(request.data))
        return _Response(_payload("pass", 0.93))

    monkeypatch.setattr(judging.urllib.request, "urlopen", urlopen)
    judge = GatewayRubricJudge(base_url="https://gateway.test", model_version="judge-pin-v1")
    case = make_case(expected={"intent": "question"}, rubric=("Asks a clear question.",))

    verdict = await judge.judge(case, {"reply": {"body": "Does Tuesday work?"}})

    assert verdict.passed is True
    assert verdict.score == 0.93
    assert verdict.model_version == "judge-resolved-v1"
    assert captured[0]["capability"] == "classification"
    assert captured[0]["modelVersion"] == "judge-pin-v1"
    body = captured[0]["input"][1]["text"]
    assert "Asks a clear question." in body
    assert "expected" not in body


async def test_a_fail_label_becomes_a_failing_verdict(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        judging.urllib.request,
        "urlopen",
        lambda request, timeout: _Response(_payload("FAIL", 0.8)),
    )
    judge = GatewayRubricJudge(base_url="https://gateway.test", model_version="judge-pin-v1")

    verdict = await judge.judge(make_case(rubric=("one",)), {})

    assert verdict.passed is False


async def test_an_unknown_label_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        judging.urllib.request,
        "urlopen",
        lambda request, timeout: _Response(_payload("maybe", 0.8)),
    )
    judge = GatewayRubricJudge(base_url="https://gateway.test", model_version="judge-pin-v1")

    with pytest.raises(HarnessError, match="unknown label"):
        await judge.judge(make_case(rubric=("one",)), {})


async def test_memory_equivalence_is_judged_on_meaning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[dict[str, Any]] = []

    def urlopen(request: Any, timeout: float) -> _Response:
        captured.append(json.loads(request.data))
        return _Response(_payload("pass", 0.88))

    monkeypatch.setattr(judging.urllib.request, "urlopen", urlopen)
    judge = GatewayRubricJudge(base_url="https://gateway.test", model_version="judge-pin-v1")

    verdict = await judge.equivalent(
        {"kind": "preference", "statement": "Prefers morning meetings."},
        {
            "kind": "preference",
            "content": "Likes to meet in the morning.",
            "confidence": 0.91,
            "sourceMessageId": "msg_7",
            "sourceThreadId": "thread_3",
        },
    )

    assert verdict.passed is True
    assert verdict.model_version == "judge-resolved-v1"
    assert captured[0]["capability"] == "classification"
    system = captured[0]["input"][0]["text"]
    user = captured[0]["input"][1]["text"]
    assert "NFR-022" in system
    assert "Prefers morning meetings." in user
    assert "Likes to meet in the morning." in user
    # Storage metadata is not part of the meaning and never reaches the judge.
    assert "msg_7" not in user
    assert "thread_3" not in user
    assert "0.91" not in user


def test_a_judge_without_a_model_pin_is_rejected() -> None:
    with pytest.raises(HarnessError, match="model version is required"):
        GatewayRubricJudge(base_url="https://gateway.test", model_version="")


def test_a_judge_without_a_gateway_url_is_rejected() -> None:
    with pytest.raises(HarnessError, match="URL is required"):
        GatewayRubricJudge(base_url="", model_version="judge-pin-v1")
