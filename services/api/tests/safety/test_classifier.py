"""C-004 classifier client (FEAT-011): parsing and fail-closed behavior."""

from __future__ import annotations

import json

import httpx
import pytest

from app.persistence.models.enums import SenderType
from app.safety.classifier import (
    ClassifierUnavailable,
    ModelGatewaySafetyClassifier,
)
from app.safety.schemas import ParticipantAgeStatus, RiskCategory, SafetyDirection


def _client(handler) -> ModelGatewaySafetyClassifier:
    return ModelGatewaySafetyClassifier(
        base_url="http://model-gateway.test",
        model_version="classifier-test",
        timeout_seconds=1.0,
        transport=httpx.MockTransport(handler),
    )


def _classification(label: str, score: float) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "capability": "classification",
            "modelVersion": "classifier-test",
            "output": {"kind": "classification", "label": label, "score": score},
            "usage": {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15},
            "cost": {"currency": "USD", "amountMicros": 0},
            "latencyMs": 12,
        },
    )


async def test_classification_is_normalized_and_composed_for_the_gateway() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        return _classification("self-harm", 0.82)

    result = await _client(handler).classify(
        body="The message text stays out of logs.",
        sender_type=SenderType.SHADOW,
        direction=SafetyDirection.OUTGOING,
        participant_age_status=ParticipantAgeStatus.ADULT,
    )

    assert result.label is RiskCategory.SELF_HARM
    assert result.score == 0.82
    assert captured["capability"] == "classification"
    assert captured["modelVersion"] == "classifier-test"
    input_items = captured["input"]
    assert input_items[0]["role"] == "system"
    assert input_items[1] == {
        "role": "user",
        "kind": "text",
        "text": "The message text stays out of logs.",
    }


async def test_unconfigured_classifier_fails_closed() -> None:
    classifier = ModelGatewaySafetyClassifier(
        base_url=None,
        model_version="unset",
        timeout_seconds=1.0,
    )

    with pytest.raises(ClassifierUnavailable):
        await classifier.classify(
            body="anything",
            sender_type=SenderType.SHADOW,
            direction=SafetyDirection.OUTGOING,
            participant_age_status=ParticipantAgeStatus.UNKNOWN,
        )


async def test_unknown_label_fails_closed() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return _classification("mildly_risky", 0.4)

    with pytest.raises(ClassifierUnavailable):
        await _client(handler).classify(
            body="anything",
            sender_type=SenderType.SHADOW,
            direction=SafetyDirection.OUTGOING,
            participant_age_status=ParticipantAgeStatus.ADULT,
        )


async def test_gateway_failure_fails_closed() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"code": "model_unavailable"})

    with pytest.raises(ClassifierUnavailable):
        await _client(handler).classify(
            body="anything",
            sender_type=SenderType.SHADOW,
            direction=SafetyDirection.OUTGOING,
            participant_age_status=ParticipantAgeStatus.ADULT,
        )


async def test_out_of_range_score_fails_closed() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return _classification("self_harm", 1.4)

    with pytest.raises(ClassifierUnavailable):
        await _client(handler).classify(
            body="anything",
            sender_type=SenderType.SHADOW,
            direction=SafetyDirection.OUTGOING,
            participant_age_status=ParticipantAgeStatus.ADULT,
        )


async def test_non_object_body_fails_closed() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=["not", "an", "object"])

    with pytest.raises(ClassifierUnavailable):
        await _client(handler).classify(
            body="anything",
            sender_type=SenderType.SHADOW,
            direction=SafetyDirection.OUTGOING,
            participant_age_status=ParticipantAgeStatus.ADULT,
        )
