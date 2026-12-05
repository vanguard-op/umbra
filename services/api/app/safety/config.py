"""Configuration for the safety gate (C-004, C-005; FEAT-011).

The classifier is a C-004 capability call. Its base URL and pinned model version
are deployment configuration; an unset gateway is a typed failure, never an
implicit allow (C-005 guarantee). The delivery threshold and the internal rate
budget are configuration because the specification names them as configurable
rather than fixed values.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SafetySettings(BaseSettings):
    """Process configuration for classification and the internal check route."""

    model_config = SettingsConfigDict(
        env_prefix="SAFETY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # C-004 names the capability and the pinned model version on every request.
    # "unset" means no classifier is configured, so every shadow message holds.
    model_gateway_url: str | None = None
    classification_model_version: str = Field(default="unset", min_length=1, max_length=128)
    classification_timeout_seconds: float = Field(default=5.0, gt=0, le=60)

    # FEAT-011: a message whose severity is above this score is not delivered.
    risk_threshold: float = Field(default=0.5, ge=0, le=1)

    # C-005 declares 429 but sets no universal budget; the module supplies one
    # per thread, like the policy and memory boundaries do.
    check_rate_limit: int = Field(default=120, ge=1, le=6000)
    check_rate_window_seconds: int = Field(default=60, ge=1, le=3600)

    @property
    def classifier_configured(self) -> bool:
        """Whether a C-004 classification call can be composed."""
        return bool(self.model_gateway_url) and self.classification_model_version != "unset"


@lru_cache(maxsize=1)
def get_safety_settings() -> SafetySettings:
    """Return the safety configuration, validated once per process."""
    return SafetySettings()
