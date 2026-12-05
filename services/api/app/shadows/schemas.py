"""Shadow wire models (C-001, Screens 5 and 18)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator, model_validator
from pydantic.alias_generators import to_camel

from app.persistence.models.enums import ShadowStatus, ShadowTone

ShadowName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=40),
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


class ShadowRead(ReadModel):
    """The full ``Shadow`` projection C-001 returns."""

    id: str
    user_id: str
    name: str
    tone: ShadowTone
    status: ShadowStatus
    model_version: str
    created_at: datetime


class UpdateCurrentShadowRequest(WireModel):
    name: ShadowName | None = None
    tone: ShadowTone | None = None

    @field_validator("name")
    @classmethod
    def _reject_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("name must not be blank")
        return value

    @model_validator(mode="after")
    def _require_a_field(self) -> UpdateCurrentShadowRequest:
        if self.name is None and self.tone is None:
            raise ValueError("At least one of name or tone is required.")
        return self


class PreviewShadowRequest(WireModel):
    tone: ShadowTone


class PreviewShadowResponse(ReadModel):
    text: str
    generated: bool
    model_version: str | None = None
