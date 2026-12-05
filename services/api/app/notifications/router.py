"""HTTP surface for notification preferences (C-001; Screen 18).

Only the two preference paths are served here. A missing preference is a 404 so
the client can show defaults and create one on save; the save upserts. Every
route is owner-scoped by the bearer principal resolved in the gateway.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.gateway.principal import Principal, require_roles
from app.notifications.dependencies import NotificationServiceDep
from app.notifications.schemas import (
    NotificationPreferenceModel,
    PutNotificationPreferenceRequest,
)
from app.persistence.models.enums import UserRole

router = APIRouter()

_owner = require_roles(UserRole.USER)
OwnerDep = Annotated[Principal, Depends(_owner)]


@router.get(
    "/notification-preference",
    response_model=NotificationPreferenceModel,
    operation_id="getNotificationPreference",
    tags=["Preferences"],
)
async def get_notification_preference(
    principal: OwnerDep,
    service: NotificationServiceDep,
) -> NotificationPreferenceModel:
    """Return the owner's digest and quiet-hours preference."""
    return await service.get_preference(user_id=principal.userId)


@router.put(
    "/notification-preference",
    response_model=NotificationPreferenceModel,
    operation_id="putNotificationPreference",
    tags=["Preferences"],
)
async def put_notification_preference(
    payload: PutNotificationPreferenceRequest,
    principal: OwnerDep,
    service: NotificationServiceDep,
) -> NotificationPreferenceModel:
    """Create or replace the owner's notification preference."""
    return await service.put_preference(user_id=principal.userId, payload=payload)


__all__ = ["router"]
