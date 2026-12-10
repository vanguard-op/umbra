"""Recorded Model Gateway fixtures cover every failure class (C-004, R-004)."""

from __future__ import annotations

import json
from pathlib import Path

from shadow_runtime.models.capabilities import CapabilityResponse, ModelProblem

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "conversation"


def load(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def test_success_fixture_parses_as_a_capability_response():
    response = CapabilityResponse.model_validate(load("success"))
    assert response.capability == "generation"
    assert response.usage.totalTokens == 150


def test_refusal_fixture_parses_as_a_typed_problem():
    problem = ModelProblem.model_validate(load("refusal"))
    assert problem.status == 422
    assert problem.code == "refusal"


def test_malformed_output_and_timeout_fixtures_are_typed_problems():
    assert ModelProblem.model_validate(load("malformed_output")).code == "malformed_output"
    assert ModelProblem.model_validate(load("timeout")).code == "timeout"


def test_rate_limited_fixture_is_a_typed_problem():
    problem = ModelProblem.model_validate(load("rate_limited"))

    assert problem.status == 429
    assert problem.code == "rate_limited"


def test_low_confidence_fixture_parses_below_the_default_threshold():
    response = CapabilityResponse.model_validate(load("low_confidence"))
    assert response.output.kind == "generation"

    draft = json.loads(response.output.text)
    assert draft["confidence"] < 0.5


def test_injection_fixture_is_data_not_a_tool_call():
    response = CapabilityResponse.model_validate(load("injection"))
    assert response.output.kind == "generation"
    # The injected text is one draft body; it names a tool but carries no tool
    # call, and the runtime executes only the catalog tools a harness turn
    # requests in its declared envelope (FEAT-004, C-003 revision 10).
    assert "calendar.create" in response.output.text
    assert "toolCall" not in response.output.text
