"""Shadow wire models (C-001, Screens 5 and 18)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator, model_validator
from pydantic.alias_generators import to_camel

from app.persistence.models.enums import (
    EmojiUse,
    ReplyLength,
    ShadowFormality,
    ShadowStatus,
    ShadowTone,
)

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
    formality: ShadowFormality
    reply_length: ReplyLength
    emoji_use: EmojiUse
    status: ShadowStatus
    model_version: str
    created_at: datetime


class UpdateCurrentShadowRequest(WireModel):
    name: ShadowName | None = None
    tone: ShadowTone | None = None
    formality: ShadowFormality | None = None
    reply_length: ReplyLength | None = None
    emoji_use: EmojiUse | None = None

    @field_validator("name")
    @classmethod
    def _reject_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("name must not be blank")
        return value

    @model_validator(mode="after")
    def _require_a_field(self) -> UpdateCurrentShadowRequest:
        if all(
            value is None
            for value in (
                self.name,
                self.tone,
                self.formality,
                self.reply_length,
                self.emoji_use,
            )
        ):
            raise ValueError(
                "At least one of name, tone, formality, replyLength, or emojiUse "
                "is required."
            )
        return self


class PreviewShadowRequest(WireModel):
    """One preview request (C-001 revision 18, FEAT-013).

    The tone preset is required; an omitted adjustment uses the saved shadow's
    value, so the preview always follows all four choices.
    """

    tone: ShadowTone
    formality: ShadowFormality | None = None
    reply_length: ReplyLength | None = None
    emoji_use: EmojiUse | None = None


class PreviewShadowResponse(ReadModel):
    text: str
    generated: bool
    model_version: str | None = None
