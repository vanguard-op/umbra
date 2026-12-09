"""HTTP surface for notification preferences and the owner's digest (C-001; Screens 18 and 27).

The preference routes read and upsert; a missing preference is a 404 so the
client can show defaults and create one on save. The digest routes list the
owner's history, read one digest with its items and counts, and accept a retry of
the latest digest only while it is failed. Every route is owner-scoped by the
bearer principal resolved in the gateway, and the service owns the transaction.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response

from app.gateway.dependencies import rate_limit
from app.gateway.principal import Principal, require_roles
from app.notifications.dependencies import NotificationServiceDep
from app.notifications.schemas import (
    DigestModel,
    DigestPage,
    NotificationPreferenceModel,
    PutNotificationPreferenceRequest,
)
from app.persistence.models.enums import UserRole

router = APIRouter()

_owner = require_roles(UserRole.USER)
OwnerDep = Annotated[Principal, Depends(_owner)]

# NFR-019 asks for per-principal, per-route limits; the specification sets no
# universal budget, so the module supplies its own. A retry is a queued write and
# gets the tighter budget.
_digest_read_limit = rate_limit(limit=120, window_seconds=60, scope="digests:read")
_digest_retry_limit = rate_limit(limit=10, window_seconds=60, scope="digests:retry")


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


@router.get(
    "/digests",
    response_model=DigestPage,
    operation_id="listDigests",
    tags=["Digests"],
    dependencies=[Depends(_digest_read_limit)],
)
async def list_digests(
    principal: OwnerDep,
    service: NotificationServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> DigestPage:
    """List the owner's digests newest period first (Screen 27)."""
    return await service.list_digests(
        owner_user_id=principal.userId,
        cursor=cursor,
        limit=limit,
    )


@router.get(
    "/digests/{digestId}",
    response_model=DigestModel,
    operation_id="getDigest",
    tags=["Digests"],
    dependencies=[Depends(_digest_read_limit)],
)
async def get_digest(
    digestId: Annotated[str, Path(min_length=1)],
    principal: OwnerDep,
    service: NotificationServiceDep,
) -> DigestModel:
    """Read one owned digest with its items and category counts."""
    return await service.get_digest(
        owner_user_id=principal.userId,
        digest_id=digestId,
    )


@router.post(
    "/digests/retry",
    status_code=202,
    operation_id="retryDigest",
    tags=["Digests"],
    dependencies=[Depends(_digest_retry_limit)],
)
async def retry_digest(
    principal: OwnerDep,
    service: NotificationServiceDep,
) -> Response:
    """Accept a rebuild of the latest digest only while it failed."""
    await service.retry_digest(owner_user_id=principal.userId)
    return Response(status_code=202)


__all__ = ["router"]