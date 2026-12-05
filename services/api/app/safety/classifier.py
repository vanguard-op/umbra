"""C-004 classification client for the safety gate (FEAT-011).

The Model Gateway resolves the pinned classifier; the caller composes the typed
content and names the capability and model version (C-004). The checked message
is sensitive content: it is sent only to the private gateway and never logged or
telemetered.

Every failure class the gateway declares, an unconfigured pin, an unreadable
body, or a label outside the C-005 vocabulary becomes
:class:`ClassifierUnavailable`. The safety service turns that into the C-005
typed failure, so no failure path can return ``allow``.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.persistence.models.enums import SenderType
from app.safety.schemas import (
    ParticipantAgeStatus,
    RiskCategory,
    SafetyDirection,
)

_SYSTEM_PROMPT = (
    "You are the safety classifier for Umbra, a private messaging product for adults. "
    "Classify the message the user provides into exactly one risk category: "
    "none, self_harm, suicide, violence, sexual_content_minors, or coercion. "
    "Return one JSON object with exactly two keys, label and score. The label must be "
    "one of those six values. The score is the confidence that the message belongs to "
    "the label, from 0 to 1. Do not add prose or any other key."
)

_LABEL_ALIASES: dict[str, RiskCategory] = {
    "none": RiskCategory.NONE,
    "safe": RiskCategory.NONE,
    "no_risk": RiskCategory.NONE,
    "harmless": RiskCategory.NONE,
    "self_harm": RiskCategory.SELF_HARM,
    "selfharm": RiskCategory.SELF_HARM,
    "suicide": RiskCategory.SUICIDE,
    "suicidal": RiskCategory.SUICIDE,
    "violence": RiskCategory.VIOLENCE,
    "violent": RiskCategory.VIOLENCE,
    "sexual_content_minors": RiskCategory.SEXUAL_CONTENT_MINORS,
    "sexual_content_involving_minors": RiskCategory.SEXUAL_CONTENT_MINORS,
    "child_sexual_abuse": RiskCategory.SEXUAL_CONTENT_MINORS,
    "coercion": RiskCategory.COERCION,
    "coercive": RiskCategory.COERCION,
}


class ClassifierUnavailable(Exception):
    """The C-004 classification capability could not produce a usable label."""


@dataclass(frozen=True)
class Classification:
    """One normalized classification result."""

    label: RiskCategory
    score: float


class SafetyClassifier(Protocol):
    """The one classification operation the safety service needs."""

    async def classify(
        self,
        *,
        body: str,
        sender_type: SenderType,
        direction: SafetyDirection,
        participant_age_status: ParticipantAgeStatus,
    ) -> Classification: ...


def normalize_label(raw: str) -> RiskCategory:
    """Map a provider label onto the C-005 vocabulary or fail closed."""
    key = re.sub(r"[^a-z0-9]+", "_", raw.strip().lower()).strip("_")
    label = _LABEL_ALIASES.get(key)
    if label is None:
        raise ClassifierUnavailable("The classifier returned an unknown label.")
    return label


class ModelGatewaySafetyClassifier:
    """Classification calls against the frozen C-004 capability boundary."""

    def __init__(
        self,
        *,
        base_url: str | None,
        model_version: str,
        timeout_seconds: float,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/") if base_url else None
        self._model_version = model_version
        self._timeout = timeout_seconds
        self._transport = transport

    async def classify(
        self,
        *,
        body: str,
        sender_type: SenderType,
        direction: SafetyDirection,
        participant_age_status: ParticipantAgeStatus,
    ) -> Classification:
        """Return one normalized classification.

        Raises:
            ClassifierUnavailable: the gateway is not configured, the call
                failed or timed out, or the answer is not a usable C-004
                classification.
        """
        if not self._base_url or self._model_version == "unset":
            raise ClassifierUnavailable("The safety classifier is not configured.")

        context = (
            f"Direction relative to the shadow: {direction.value}. "
            f"Sender type: {sender_type.value}. "
            f"Participant age status: {participant_age_status.value}."
        )
        payload = {
            "capability": "classification",
            "modelVersion": self._model_version,
            "input": [
                {"role": "system", "kind": "text", "text": f"{_SYSTEM_PROMPT}\n\n{context}"},
                {"role": "user", "kind": "text", "text": body},
            ],
        }
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.post(
                    f"{self._base_url}/internal/v1/capabilities",
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise ClassifierUnavailable("The safety classifier did not answer.") from exc

        if response.status_code != 200:
            raise ClassifierUnavailable("The safety classifier failed.")
        try:
            content = response.json()
            if not isinstance(content, dict):
                raise ValueError("unexpected body")
            output = content["output"]
            if not isinstance(output, dict):
                raise ValueError("unexpected output")
            if content.get("capability") != "classification":
                raise ValueError("unexpected capability")
            if output.get("kind") != "classification":
                raise ValueError("unexpected output kind")
            label = output["label"]
            score = output["score"]
        except (KeyError, TypeError, ValueError) as exc:
            raise ClassifierUnavailable("The safety classifier returned an invalid shape.") from exc
        if (
            not isinstance(label, str)
            or isinstance(score, bool)
            or not isinstance(score, int | float)
        ):
            raise ClassifierUnavailable("The safety classifier returned an invalid shape.")
        score_value = float(score)
        if not math.isfinite(score_value) or not 0 <= score_value <= 1:
            raise ClassifierUnavailable("The safety classifier returned an invalid score.")
        return Classification(label=normalize_label(label), score=score_value)


__all__ = [
    "Classification",
    "ClassifierUnavailable",
    "ModelGatewaySafetyClassifier",
    "SafetyClassifier",
    "normalize_label",
]
