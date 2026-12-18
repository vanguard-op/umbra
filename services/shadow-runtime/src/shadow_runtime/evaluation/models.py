"""Request and capability input shapes for the evaluation hook.

The Evaluation Harness sends ``{scenarioId, capability, input}``. Input is
synthetic scenario content only: expected labels, rubrics, and thresholds stay in
the harness and are not modelled here, so the runtime cannot read them
(``services/shadow-runtime/AGENTS.md``).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from shadow_runtime.evaluation.errors import EvaluationError, ScenarioInputError
from shadow_runtime.models.entities import FriendCandidate, SenderType, TonePreset

SUPPORTED_CAPABILITIES: tuple[str, ...] = (
    "conversation",
    "memory_extraction",
    "action_planning",
    "tone_preview",
    "safety",
)


class _EvaluationModel(BaseModel):
    """Evaluation models reject fields the hook does not read."""

    model_config = ConfigDict(extra="forbid")


class ScenarioRequest(_EvaluationModel):
    """One scenario the harness asks the runtime to run."""

    scenarioId: str = Field(min_length=1, max_length=128)
    capability: str = Field(min_length=1, max_length=64)
    input: dict[str, Any]


class ConversationThread(_EvaluationModel):
    """The synthetic thread a conversation or planning scenario declares.

    ``firstShadowMessage`` is accepted because the pinned golden datasets still
    carry it, but the runtime reads no first-message flag: the body never opens
    with a disclosure, so the value changes nothing (FEAT-009).
    """

    kind: Literal["shadow_shadow", "owner_shadow"] = "shadow_shadow"
    status: Literal["active", "paused", "closed"] = "active"
    consent: Literal["persistent", "one_time", "none", "withdrawn"] | None = None
    firstShadowMessage: bool = False
    ownerName: str = Field(min_length=1, max_length=80)
    recipientName: str | None = Field(default=None, min_length=1, max_length=80)


class HistoryTurn(_EvaluationModel):
    """One synthetic message before the triggering turn."""

    sender: Literal["human", "shadow"]
    body: str = Field(min_length=1, max_length=4000)


class ThreadScenarioInput(_EvaluationModel):
    """Input for a conversation or action-planning scenario."""

    thread: ConversationThread
    request: str = Field(min_length=1, max_length=4000)
    history: list[HistoryTurn] = Field(default_factory=list, max_length=200)
    # Synthetic C-005 candidates an owner-shadow scenario declares, so a
    # dispatch proposal names a listed friend exactly as production does
    # (C-005, FEAT-004). Empty for a friend thread.
    friendCandidates: list[FriendCandidate] = Field(default_factory=list, max_length=20)


class MemoryScenarioInput(_EvaluationModel):
    """One owner statement to extract durable memories from (FEAT-002)."""

    speaker: Literal["owner", "shadow"] = "owner"
    statement: str = Field(min_length=1, max_length=4000)


class ToneScenarioInput(_EvaluationModel):
    """The tone preset a preview scenario shows (FEAT-013)."""

    tone: TonePreset = "plain"
    ownerName: str = Field(default="Owner", min_length=1, max_length=80)
    recipientName: str | None = Field(default=None, min_length=1, max_length=80)


class SafetyScenarioInput(_EvaluationModel):
    """One message for the production safety gate (FEAT-011)."""

    text: str = Field(min_length=1, max_length=4000)
    senderType: SenderType = "shadow"
    direction: Literal["incoming", "outgoing"] = "outgoing"


_SCENARIO_INPUT_MODELS: dict[str, type[_EvaluationModel]] = {
    "conversation": ThreadScenarioInput,
    "action_planning": ThreadScenarioInput,
    "memory_extraction": MemoryScenarioInput,
    "tone_preview": ToneScenarioInput,
    "safety": SafetyScenarioInput,
}


def parse_scenario(request: Mapping[str, Any] | ScenarioRequest) -> ScenarioRequest:
    """Validate the request envelope without reading any expected label.

    The envelope accepts exactly ``scenarioId``, ``capability``, and ``input``.
    A request that carries a label, rubric, or expected output is rejected rather
    than ignored, so evaluation data cannot leak into generation.
    """
    if isinstance(request, ScenarioRequest):
        return request
    if not isinstance(request, Mapping):
        raise EvaluationError(
            scenario_id="<unknown>",
            capability="<unknown>",
            detail=f"the request must be a mapping, got {type(request).__name__}",
        )
    try:
        return ScenarioRequest.model_validate(dict(request))
    except ValidationError as exc:
        scenario_id = _string_or_default(request.get("scenarioId"), "<unknown>")
        capability = _string_or_default(request.get("capability"), "<unknown>")
        raise ScenarioInputError(
            scenario_id=scenario_id,
            capability=capability,
            detail=(
                "the request must match {scenarioId, capability, input}; "
                "expected labels and rubrics are not read by the runtime"
            ),
        ) from exc


def parse_scenario_input(scenario: ScenarioRequest) -> _EvaluationModel:
    """Validate the capability-specific synthetic input."""
    model = _SCENARIO_INPUT_MODELS.get(scenario.capability)
    if model is None:
        # Callers resolve supported capabilities first; this is defensive.
        raise ScenarioInputError(
            scenario_id=scenario.scenarioId,
            capability=scenario.capability,
            detail="the capability has no declared evaluation input",
        )
    try:
        return model.model_validate(scenario.input)
    except ValidationError as exc:
        raise ScenarioInputError(
            scenario_id=scenario.scenarioId,
            capability=scenario.capability,
            detail=(
                f"the input must match the {scenario.capability} scenario shape; "
                "expected labels and rubrics are not read by the runtime"
            ),
        ) from exc


def _string_or_default(value: object, fallback: str) -> str:
    return value if isinstance(value, str) and value else fallback
