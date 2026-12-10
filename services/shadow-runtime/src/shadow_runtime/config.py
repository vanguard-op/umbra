"""Typed runtime settings with one generation pin per capability (C-003).

Every model-backed capability carries its own provider, model version,
temperature, top-p, and seed. The values are sent to the Model Gateway on every
call and stamped on every turn, so a turn can be reproduced from its stamps
without owner content (NFR-010, R-010).

Secrets enter through the environment and have no default value (NFR-017).
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from shadow_runtime import ADK_VERSION_PIN

_PACKAGE_ROOT = Path(__file__).resolve().parent


class RuntimeCapability(StrEnum):
    """One model-backed capability the runtime pins and stamps."""

    CONVERSATION = "conversation"
    MEMORY_EXTRACTION = "memory_extraction"
    ACTION_PLANNING = "action_planning"
    TONE = "tone"


class GenerationPin(BaseModel):
    """The full generation pin for one capability; no field has a default."""

    model_config = ConfigDict(extra="forbid")

    provider: str = Field(min_length=1, max_length=64)
    model_version: str = Field(min_length=1, max_length=128)
    temperature: float = Field(ge=0, le=2)
    top_p: float = Field(ge=0, le=1)
    seed: int


class CapabilityPins(BaseModel):
    """One complete generation pin per runtime capability."""

    model_config = ConfigDict(extra="forbid")

    conversation: GenerationPin
    memory_extraction: GenerationPin
    action_planning: GenerationPin
    tone: GenerationPin

    def for_capability(self, capability: RuntimeCapability) -> GenerationPin:
        """Return the pin that governs ``capability``."""
        return getattr(self, capability.value)


class Settings(BaseSettings):
    """Process configuration read from the environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="umbra-shadow-runtime", min_length=1, max_length=64)
    environment: Literal["development", "test", "staging", "production"] = "development"
    build_version: str = Field(default="0.0.0", min_length=1, max_length=128)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    host: str = "127.0.0.1"
    port: int = Field(default=8081, ge=1, le=65535)

    # The session cache carries credentials, so it has no default.
    redis_url: SecretStr

    # Domain-service boundaries. They hold no credentials; mutual TLS is
    # terminated by the service mesh.
    model_gateway_url: str = Field(min_length=1)
    memory_service_url: str = Field(min_length=1)
    policy_engine_url: str = Field(min_length=1)
    conversation_service_url: str = Field(min_length=1)
    safety_service_url: str = Field(min_length=1)

    service_timeout_seconds: float = Field(default=5.0, gt=0, le=120)

    # The runtime holds one Redis client shared by the turn session store and
    # the ADK session service. redis-py defaults a pool to 100 connections; a 2x
    # NFR-001 burst can exceed that, and an exhausted pool raises
    # MaxConnectionsError inside the turn, so the client sees a 500 instead of
    # a reply. Size it for the declared burst.
    redis_max_connections: int = Field(default=400, ge=1, le=10_000)

    # The shared domain-service HTTP client is deliberately bounded at the
    # httpx default. When a dependency slows, a larger pool would push more
    # concurrent internal reads into the gateway and exhaust its database pool;
    # the bound turns that pressure into a typed fallback instead. Raise it
    # only together with the gateway's database pool.
    service_max_connections: int = Field(default=100, ge=1, le=10_000)
    service_max_keepalive_connections: int = Field(default=20, ge=0, le=10_000)

    capability_pins: CapabilityPins

    reply_max_length: int = Field(default=4000, ge=1)
    max_output_tokens: int = Field(default=1024, ge=1)
    context_memory_limit: int = Field(default=40, ge=0, le=50)
    # A session turn fetches the whole C-005 window (at most 200 messages), keeps
    # the newest messages inside the character budget, and compacts the rest into
    # the session summary instead of reading a fixed 22-message slice (FEAT-004).
    context_fetch_messages: int = Field(default=200, ge=1, le=200)
    context_message_limit: int = Field(default=22, ge=0, le=200)
    context_summary_char_limit: int = Field(default=4_000, ge=0, le=20_000)
    context_char_budget: int = Field(default=48_000, ge=1_000, le=200_000)
    harness_max_steps: int = Field(default=3, ge=1, le=6)
    harness_search_limit: int = Field(default=10, ge=1, le=50)
    confidence_threshold: float = Field(default=0.5, ge=0, le=1)
    safety_threshold: float = Field(default=0.5, ge=0, le=1)

    session_ttl_seconds: int = Field(default=604_800, ge=1)
    idempotency_ttl_seconds: int = Field(default=86_400, ge=1)

    prompt_manifest_path: Path = _PACKAGE_ROOT / "prompts" / "manifest.json"
    template_manifest_path: Path = _PACKAGE_ROOT / "templates" / "manifest.json"
    tool_catalog_path: Path = _PACKAGE_ROOT / "tools" / "catalog.json"
    harness_catalog_path: Path = _PACKAGE_ROOT / "tools" / "orchestration.json"

    @field_validator("redis_url")
    @classmethod
    def _validate_redis_url(cls, value: SecretStr) -> SecretStr:
        url = value.get_secret_value()
        if not url.startswith(("redis://", "rediss://")):
            raise ValueError("REDIS_URL must use the redis or rediss scheme")
        return value


def installed_adk_version() -> str:
    """Return the installed ``google-adk`` version.

    Imported lazily so importing the package for contract checks does not require
    the optional runtime dependency.
    """
    from importlib.metadata import version

    return version("google-adk")


def verify_adk_pin() -> None:
    """Refuse to start when the installed ADK minor differs from the pin.

    An ADK upgrade changes agent behavior, so it must be tested by the contract
    suite and the Evaluation Harness before it serves traffic
    (``docs/Umbra/architecture.md``).
    """
    from shadow_runtime.errors import ConfigurationError

    installed = installed_adk_version()
    if _minor(installed) != _minor(ADK_VERSION_PIN):
        raise ConfigurationError(
            f"google-adk {installed} does not match the pinned minor {ADK_VERSION_PIN}"
        )


def _minor(version: str) -> str:
    return ".".join(version.split(".")[:2])


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process settings, validated once."""
    return Settings()
