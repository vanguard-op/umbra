"""The inbound job envelope shared by every worker topic.

An envelope that fails validation is dead-lettered whole; a handler never reads a
partially parsed job (``services/workers/AGENTS.md``). The payload is a mapping
because each topic declares its own Pydantic model and validates it before use.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Envelope(BaseModel):
    """One queued job and the metadata an operator needs to trace it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    job_id: str = Field(min_length=1, max_length=64)
    topic: str = Field(min_length=1, max_length=120)
    attempt: int = Field(default=1, ge=1, le=100)
    correlation_id: str = Field(min_length=1, max_length=120)
    occurred_at: datetime
    payload: dict[str, Any]

    @field_validator("job_id", "topic", "correlation_id")
    @classmethod
    def _trim(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped

    def next_attempt(self) -> Envelope:
        """Return a copy to re-enqueue after a retryable failure."""
        return self.model_copy(update={"attempt": self.attempt + 1})

    def to_json(self) -> str:
        """Serialize for the queue; timestamps stay ISO-8601."""
        return self.model_dump_json()


__all__ = ["Envelope"]
