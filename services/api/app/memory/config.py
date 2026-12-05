"""Configuration for the memory service.

The memory service holds the owner's memories in the primary relational store and
their vectors in the memory vector index (``docs/Umbra/architecture.md``). The
Model Gateway embedding capability is C-004; its base URL and model pin are
deployment configuration, never a value inferred by the caller. An unset gateway
leaves the service in its declared fallback: memories are still stored and
retrieved by recency, and nothing is sent to a provider (NFR degradation table).
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class MemorySettings(BaseSettings):
    """Process configuration for memory storage, indexing, and retrieval."""

    model_config = SettingsConfigDict(
        env_prefix="MEMORY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # C-004 is called over the private service network; the caller names the
    # capability and the pinned model version on every request. No default pin is
    # invented here: "unset" means the embedding capability is not configured.
    model_gateway_url: str | None = None
    embedding_model_version: str = Field(default="unset", min_length=1, max_length=128)
    embedding_dimensions: int = Field(default=1536, ge=1, le=16384)
    embedding_timeout_seconds: float = Field(default=5.0, gt=0, le=60)

    # Contradiction detection is deterministic: two statements of the same kind
    # that share this much normalized vocabulary but disagree on negation are a
    # contradiction, so the newer confirmation wins and the older is flagged
    # (FEAT-002).
    contradiction_overlap: float = Field(default=0.5, ge=0, le=1)

    # C-005 declares 429 but sets no universal internal budget; the module
    # supplies one like the policy decision boundary does.
    retrieval_rate_limit: int = Field(default=120, ge=1, le=6000)
    retrieval_rate_window_seconds: int = Field(default=60, ge=1, le=3600)

    @property
    def embedding_configured(self) -> bool:
        """Whether a C-004 embedding call can be composed from this configuration."""
        return bool(self.model_gateway_url) and self.embedding_model_version != "unset"


@lru_cache(maxsize=1)
def get_memory_settings() -> MemorySettings:
    """Return the memory configuration, validated once per process."""
    return MemorySettings()
