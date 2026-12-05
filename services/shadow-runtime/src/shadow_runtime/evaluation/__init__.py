"""Runtime evaluation hook for the Evaluation Harness (NFR-022 to NFR-025).

``run_scenario(request)`` accepts ``{scenarioId, capability, input}`` and returns
``{output, versionStamps}``. It routes generation capabilities through the same
``TurnPipeline`` and ADK path production serves and reads no expected label,
rubric, or threshold (``services/shadow-runtime/AGENTS.md``).
"""

from __future__ import annotations

from shadow_runtime.evaluation.errors import (
    EvaluationError,
    ScenarioInputError,
    UnsupportedCapability,
)
from shadow_runtime.evaluation.models import SUPPORTED_CAPABILITIES, ScenarioRequest
from shadow_runtime.evaluation.runner import run_scenario

__all__ = [
    "SUPPORTED_CAPABILITIES",
    "EvaluationError",
    "ScenarioInputError",
    "ScenarioRequest",
    "UnsupportedCapability",
    "run_scenario",
]
