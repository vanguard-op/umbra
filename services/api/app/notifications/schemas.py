"""Request and response schemas for notifications (C-001; Screen 18, Screen 11).

The projection uses the property names ``.contracts/schemas/NotificationPreference.json``
declares. Optional entity properties are omitted from a response rather than sent
as ``null``; a present ``null`` would violate the declared string type. Unknown
request fields are rejected before domain logic runs.
"""

from __future__ import annotations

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
from app.persistence.models.enums import NotificationChannel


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


__all__ = ["NotificationPreferenceModel", "PutNotificationPreferenceRequest"]
