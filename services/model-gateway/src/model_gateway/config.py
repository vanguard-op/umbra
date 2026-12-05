"""Process configuration and the per-capability model pins.

The deployment's model configuration store supplies one pin per capability:
provider, model version, generation limits, pricing, retry bound, and rate
limit. The gateway never invents a pin, price, or provider default; a missing
pin is a typed configuration failure (C-004).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr
from pydantic.alias_generators import to_camel
from pydantic_settings import BaseSettings, SettingsConfigDict

from model_gateway.contract import Capability


class CapabilityPin(BaseModel):
    """One pinned model configuration for a single capability."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    provider: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    input_micros_per_million_tokens: int = Field(ge=0)
    output_micros_per_million_tokens: int = Field(ge=0)
    requests_per_minute: int = Field(ge=1)
    timeout_seconds: float = Field(gt=0)
    max_retries: int = Field(ge=0, le=5)
    retry_backoff_seconds: float = Field(ge=0)


class Settings(BaseSettings):
    """Process configuration read from the environment.

    The provider credential has no default: an unset key leaves the gateway in a
    typed configuration-failure state rather than sending a placeholder header
    (NFR-017).
    """

    model_config = SettingsConfigDict(
        env_prefix="MODEL_GATEWAY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "test", "staging", "production"] = "development"
    build_version: str = Field(default="0.0.0", min_length=1, max_length=128)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    provider_name: str | None = Field(default=None, min_length=1)
    provider_base_url: HttpUrl | None = None
    provider_api_key: SecretStr | None = None

    capability_pins: dict[Capability, CapabilityPin] = Field(default_factory=dict)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process settings, validated once."""
    return Settings()
