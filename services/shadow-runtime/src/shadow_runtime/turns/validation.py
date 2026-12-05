"""Pydantic validation of a generation output.

A model draft is accepted only when it matches its capability's declared
response model with extra fields forbidden. A malformed draft is a model failure,
never a partially delivered reply (C-003).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ValidationError

from shadow_runtime.errors import ConfigurationError, ModelUnavailable
from shadow_runtime.models.capabilities import RESPONSE_MODELS
from shadow_runtime.turns.artifacts import PromptRegistry


def response_model_for(prompts: PromptRegistry, capability: Any) -> type[BaseModel]:
    """Return the response model the active prompt advertises."""
    entry = prompts.entry(capability)
    try:
        return RESPONSE_MODELS[entry.responseModel]
    except KeyError as exc:
        raise ConfigurationError("The prompt names an unknown response model.") from exc


def validate_generation(text: str, *, model: type[BaseModel]) -> BaseModel:
    """Parse one generation output into its declared response model."""
    try:
        return model.model_validate_json(text)
    except ValidationError as exc:
        raise ModelUnavailable("The model returned output outside its declared shape.") from exc
