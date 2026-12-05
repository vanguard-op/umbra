"""Wire models for the memory surface (C-001, C-005; FEAT-002, Screen 17).

The entity shape comes from ``docs/Umbra/schema.md`` and is never retyped here:
``ShadowMemoryRead`` mirrors the generated ``ShadowMemory`` schema, and the
request models narrow only the properties a caller may write. The internal C-005
retrieval models carry the contract's transport-only fields.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from pydantic.alias_generators import to_camel

from app.persistence.models.enums import MemoryKind, MemoryStatus

MemoryContent = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
]
OpaqueIdentifier = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=64),
]
RetrievalText = Annotated[
    str,
    StringConstraints(min_length=1, max_length=4000),
]


class WireModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


class ReadModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class ShadowMemoryRead(ReadModel):
    """One ``ShadowMemory`` as C-001 returns it to its owner."""

    id: str
    shadow_id: str
    kind: MemoryKind
    content: str
    # C-001 does not require the source links; a memory without a live source
    # omits the property instead of sending null (FEAT-002 source-removed state).
    source_thread_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    source_message_id: str | None = Field(default=None, exclude_if=lambda value: value is None)
    confidence: float = Field(ge=0, le=1)
    status: MemoryStatus
    created_at: datetime
    updated_at: datetime


class ShadowMemoryPage(ReadModel):
    items: list[ShadowMemoryRead]
    next_cursor: str | None = None


class CreateShadowMemoryRequest(WireModel):
    """A memory the owner adds directly; it is confirmed by the act of adding it."""

    kind: MemoryKind
    content: MemoryContent


class UpdateShadowMemoryRequest(WireModel):
    """Confirm, correct, or remove one memory (Screen 17)."""

    content: MemoryContent | None = None
    status: MemoryStatus | None = None

    @model_validator(mode="after")
    def _require_a_field(self) -> UpdateShadowMemoryRequest:
        if self.content is None and self.status is None:
            raise ValueError("At least one of content or status is required.")
        return self


class MemoryCandidate(WireModel):
    """One extracted candidate the Shadow Runtime may persist (C-003, FEAT-002)."""

    kind: MemoryKind
    content: MemoryContent
    confidence: float = Field(ge=0, le=1)
    source_thread_id: OpaqueIdentifier | None = None
    source_message_id: OpaqueIdentifier | None = None


class MemoryRetrievalRequest(WireModel):
    """One C-005 retrieval for a turn."""

    shadow_id: OpaqueIdentifier
    thread_id: OpaqueIdentifier
    query: RetrievalText
    limit: int = Field(ge=1, le=50)
    kinds: list[MemoryKind] | None = Field(default=None, max_length=4)


class RetrievedMemory(ReadModel):
    memory: ShadowMemoryRead
    relevance: float = Field(ge=0, le=1)


class MemoryRetrievalResponse(ReadModel):
    memories: list[RetrievedMemory] = Field(max_length=50)
