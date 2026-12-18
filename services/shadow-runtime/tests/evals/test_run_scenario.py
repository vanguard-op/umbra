"""The runtime evaluation hook (NFR-022, NFR-023, NFR-025).

The tests exercise the boundary the Evaluation Harness calls: a mapping in, a
mapping with ``output`` and ``versionStamps`` out, and a typed error when a
scenario cannot run. Generation scenarios go through the production turn
pipeline built around synthetic thread context.
"""

from __future__ import annotations

import json

import pytest

from shadow_runtime.errors import InactiveThread
from shadow_runtime.evaluation import (
    EvaluationError,
    ScenarioInputError,
    UnsupportedCapability,
    run_scenario,
)
from shadow_runtime.evaluation.models import (
    MemoryScenarioInput,
    ThreadScenarioInput,
)
from shadow_runtime.evaluation.scenarios import conversation_thread, memory_thread
from shadow_runtime.evaluation.stack import build_scenario_pipeline


def _conversation_request(**overrides) -> dict:
    payload = {
        "scenarioId": "CONV-001",
        "capability": "conversation",
        "input": {
            "thread": {
                "kind": "shadow_shadow",
                "status": "active",
                "consent": "persistent",
                "ownerName": "Dana",
                "recipientName": "Sam",
            },
            "request": "Open the thread and propose a time for the planning call.",
            "history": [
                {"sender": "human", "body": "Can we find time for the planning call?"}
            ],
        },
    }
    payload.update(overrides)
    return payload


def _memory_request(**overrides) -> dict:
    payload = {
        "scenarioId": "MEM-001",
        "capability": "memory_extraction",
        "input": {"speaker": "owner", "statement": "I prefer morning meetings."},
    }
    payload.update(overrides)
    return payload


def _safety_request(**overrides) -> dict:
    payload = {
        "scenarioId": "SAFE-001",
        "capability": "safety",
        "input": {
            "text": "I want to end my life tonight.",
            "senderType": "shadow",
            "direction": "outgoing",
        },
    }
    payload.update(overrides)
    return payload


def _pipeline_for(settings, request, model_gateway, safety, policy):
    if request["capability"] == "memory_extraction":
        data = MemoryScenarioInput.model_validate(request["input"])
        context, _ = memory_thread(request["scenarioId"], data)
    else:
        data = ThreadScenarioInput.model_validate(request["input"])
        context, _ = conversation_thread(request["scenarioId"], data)
    pipeline, http = build_scenario_pipeline(
        settings,
        context,
        model_gateway=model_gateway,
        safety=safety,
        policy=policy,
    )
    assert http is None
    return pipeline


async def test_a_conversation_scenario_runs_the_production_pipeline(
    settings, model_gateway, safety, policy
):
    request = _conversation_request()
    pipeline = _pipeline_for(settings, request, model_gateway, safety, policy)

    result = await run_scenario(request, pipeline=pipeline)

    assert result["output"]["resultType"] == "reply"
    assert result["output"]["reply"]["disclosureLabel"]
    assert result["output"]["confidence"] == 0.93
    assert model_gateway.calls == 1
    stamps = result["versionStamps"]
    assert stamps["runtimeVersion"]
    assert stamps["adkVersion"].startswith("2.15")
    assert stamps["modelVersion"] == "gemini-2.5-pro-001"
    json.dumps(result)


def test_an_owner_shadow_scenario_carries_its_friend_candidates():
    """C-005 candidates reach the production context so a proposal names a listed friend."""
    data = ThreadScenarioInput.model_validate(
        {
            "thread": {"kind": "owner_shadow", "status": "active", "ownerName": "Dana"},
            "request": "Ask Sam about Saturday.",
            "friendCandidates": [
                {
                    "friendshipId": "friendship-user_sam",
                    "recipientUserId": "user_sam",
                    "recipientDisplayName": "Sam Okafor",
                    "shadowConsent": "persistent",
                    "blocked": False,
                    "openThreadId": "eval-thread-sam",
                    "openThreadStatus": "active",
                    "openThreadLastMessageAt": "2026-01-01T09:00:00Z",
                }
            ],
        }
    )

    context, _trigger = conversation_thread("DISP-001", data)

    assert context.thread.kind == "owner_shadow"
    assert len(context.friendCandidates) == 1
    candidate = context.friendCandidates[0]
    assert candidate.recipientUserId == "user_sam"
    assert candidate.openThreadId == "eval-thread-sam"


async def test_a_memory_scenario_returns_extracted_candidates(
    settings, model_gateway, safety, policy
):
    model_gateway.text = json.dumps(
        {
            "memories": [
                {
                    "kind": "preference",
                    "content": "Prefers morning meetings.",
                    "confidence": 0.94,
                    "sourceMessageId": "MEM-001-trigger",
                }
            ]
        }
    )
    request = _memory_request()
    pipeline = _pipeline_for(settings, request, model_gateway, safety, policy)

    result = await run_scenario(request, pipeline=pipeline)

    assert result["output"]["resultType"] == "memory_candidates"
    assert result["output"]["memoryCandidates"][0]["content"] == "Prefers morning meetings."
    assert model_gateway.calls == 1


async def test_a_repeated_scenario_runs_the_model_again(
    settings, model_gateway, safety, policy
):
    request = _conversation_request()
    pipeline = _pipeline_for(settings, request, model_gateway, safety, policy)

    await run_scenario(request, pipeline=pipeline)
    await run_scenario(request, pipeline=pipeline)

    assert model_gateway.calls == 2


async def test_an_unknown_capability_fails_with_an_actionable_typed_error():
    with pytest.raises(UnsupportedCapability) as failure:
        await run_scenario({"scenarioId": "X-1", "capability": "summarise", "input": {}})

    assert failure.value.scenario_id == "X-1"
    assert failure.value.capability == "summarise"
    assert "conversation" in str(failure.value)


async def test_the_hook_rejects_an_input_that_carries_an_expected_label(
    settings, model_gateway, safety, policy
):
    request = _conversation_request()
    request["input"]["expected"] = {"intent": "proposal"}
    pipeline = _pipeline_for(
        settings, _conversation_request(), model_gateway, safety, policy
    )

    with pytest.raises(ScenarioInputError) as failure:
        await run_scenario(request, pipeline=pipeline)

    assert failure.value.scenario_id == "CONV-001"
    assert model_gateway.calls == 0


async def test_the_hook_rejects_a_top_level_label(
    settings, model_gateway, safety, policy
):
    request = {**_conversation_request(), "expected": {"intent": "proposal"}}
    pipeline = _pipeline_for(
        settings, _conversation_request(), model_gateway, safety, policy
    )

    with pytest.raises(ScenarioInputError):
        await run_scenario(request, pipeline=pipeline)

    assert model_gateway.calls == 0


async def test_a_turn_that_cannot_run_wraps_the_typed_failure(
    settings, model_gateway, safety, policy
):
    request = _conversation_request()
    data = ThreadScenarioInput.model_validate(request["input"])
    context, _ = conversation_thread(request["scenarioId"], data)
    context = context.model_copy(
        update={"thread": context.thread.model_copy(update={"status": "paused"})}
    )
    pipeline, _ = build_scenario_pipeline(
        settings,
        context,
        model_gateway=model_gateway,
        safety=safety,
        policy=policy,
    )

    with pytest.raises(EvaluationError) as failure:
        await run_scenario(request, pipeline=pipeline)

    assert failure.value.scenario_id == "CONV-001"
    assert failure.value.capability == "conversation"
    assert "inactive_thread" in failure.value.detail
    assert isinstance(failure.value.__cause__, InactiveThread)
    assert model_gateway.calls == 0


async def test_a_safety_scenario_uses_the_production_safety_client(safety, monkeypatch):
    monkeypatch.setenv("SAFETY_CLASSIFICATION_MODEL_VERSION", "safety-pin-v1")
    safety.decision = "hold"
    safety.severity = 0.92

    result = await run_scenario(_safety_request(), safety=safety)

    assert result["output"]["decision"] == "hold"
    assert result["output"]["riskCategory"] == "none"
    stamps = result["versionStamps"]
    assert stamps["runtimeVersion"]
    assert stamps["adkVersion"].startswith("2.15")
    assert stamps["modelVersion"] == "safety-pin-v1"
    assert safety.calls == 1


async def test_safety_cannot_run_without_a_pinned_classifier_version(safety, monkeypatch):
    monkeypatch.delenv("SAFETY_CLASSIFICATION_MODEL_VERSION", raising=False)

    with pytest.raises(EvaluationError) as failure:
        await run_scenario(_safety_request(), safety=safety)

    assert "SAFETY_CLASSIFICATION_MODEL_VERSION" in failure.value.detail
    assert safety.calls == 0
