"""Request and response schemas for notifications (C-001; Screens 18, 27, and 11).

The preference projection uses the property names
``.contracts/schemas/NotificationPreference.json`` declares and omits an absent
optional value rather than sending ``null``. A digest response is the
transport-only ``DigestView`` envelope: the Digest and DigestItem properties by
their generated schema names, plus the item list and category counts Screen 27
reads. Unknown request fields are rejected before domain logic runs.
"""

from __future__ import annotations

from datetime import datetime
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_serializer,
    model_validator,
)
from pydantic.alias_generators import to_camel

from app.notifications.quiet_hours import validate_quiet_window
from app.persistence.models.enums import (
    DigestItemCategory,
    DigestState,
    DigestTargetType,
    NotificationChannel,
)


class _ResponseModel(BaseModel):
    """A response projection that drops unset optional entity properties."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )

    @model_serializer(mode="wrap")
    def _drop_unset(self, handler: object) -> object:
        data = handler(self)  # type: ignore[operator]
        if isinstance(data, dict):
            return {key: value for key, value in data.items() if value is not None}
        return data


class _DigestResponseModel(BaseModel):
    """A digest projection that keeps a declared null such as deliveredAt."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )


class NotificationPreferenceModel(_ResponseModel):
    """One owner's digest and quiet-hours settings."""

    id: str
    user_id: str
    digest_hour: int
    channels: NotificationChannel
    quiet_start: str | None = None
    quiet_end: str | None = None


class PutNotificationPreferenceRequest(BaseModel):
    """Body of ``putNotificationPreference``: a full create-or-replace."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    digest_hour: int = Field(ge=0, le=23)
    channels: NotificationChannel
    quiet_start: str | None = Field(default=None, max_length=8)
    quiet_end: str | None = Field(default=None, max_length=8)

    @model_validator(mode="after")
    def _check_quiet_window(self) -> Self:
        if (self.quiet_start is None) != (self.quiet_end is None):
            raise ValueError("quietStart and quietEnd must be supplied together")
        if self.quiet_start is not None and self.quiet_end is not None:
            validate_quiet_window(self.quiet_start, self.quiet_end)
        return self


class DigestItemModel(_DigestResponseModel):
    """One thread, action, or waiting approval a digest lists by identifier."""

    id: str
    digest_id: str
    category: DigestItemCategory
    target_type: DigestTargetType
    target_id: str
    occurred_at: datetime


class DigestCountsModel(BaseModel):
    """The count of a digest's items in each category (Screen 27)."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    resolved_thread: int = Field(ge=0)
    executed_action: int = Field(ge=0)
    pending_approval: int = Field(ge=0)
    unfinished: int = Field(ge=0)


class DigestModel(_DigestResponseModel):
    """One digest with its items and category counts."""

    id: str
    user_id: str
    period_start: datetime
    period_end: datetime
    generated_at: datetime
    state: DigestState
    delivered_at: datetime | None
    items: list[DigestItemModel]
    counts: DigestCountsModel


class DigestPage(BaseModel):
    """One cursor page of the owner's digests, newest first."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    items: list[DigestModel]
    next_cursor: str | None


__all__ = [
    "DigestCountsModel",
    "DigestItemModel",
    "DigestModel",
    "DigestPage",
    "NotificationPreferenceModel",
    "PutNotificationPreferenceRequest",
]