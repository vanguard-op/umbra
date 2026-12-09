"""HTTP surface for the owner's shadow (C-001, Screens 5 and 18)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.gateway.principal import Principal, require_roles
from app.persistence.models.enums import UserRole
from app.shadows.dependencies import ShadowServiceDep
from app.shadows.schemas import (
    PreviewShadowRequest,
    PreviewShadowResponse,
    ShadowRead,
    UpdateCurrentShadowRequest,
)

router = APIRouter(tags=["Shadows"])

_owner = require_roles(UserRole.USER)


@router.get(
    "/shadows/me",
    operation_id="getCurrentShadow",
    response_model=ShadowRead,
)
async def get_current_shadow(
    principal: Annotated[Principal, Depends(_owner)],
    service: ShadowServiceDep,
) -> ShadowRead:
    """Return the shadow owned by the bearer session."""
    shadow = await service.get_for_owner(principal.userId)
    return ShadowRead.model_validate(shadow)


@router.patch(
    "/shadows/me",
    operation_id="updateCurrentShadow",
    response_model=ShadowRead,
)
async def update_current_shadow(
    payload: UpdateCurrentShadowRequest,
    principal: Annotated[Principal, Depends(_owner)],
    service: ShadowServiceDep,
) -> ShadowRead:
    """Name the shadow or change its voice; status and model version stay server-owned."""
    shadow = await service.update_for_owner(
        principal.userId,
        name=payload.name,
        tone=payload.tone,
        formality=payload.formality,
        reply_length=payload.reply_length,
        emoji_use=payload.emoji_use,
    )
    return ShadowRead.model_validate(shadow)


@router.post(
    "/shadows/me/preview",
    operation_id="previewShadowReply",
    response_model=PreviewShadowResponse,
    response_model_exclude_none=True,
)
async def preview_shadow_reply(
    payload: PreviewShadowRequest,
    principal: Annotated[Principal, Depends(_owner)],
    service: ShadowServiceDep,
) -> PreviewShadowResponse:
    """Return a sample reply in the chosen voice."""
    preview = await service.preview(
        principal.userId,
        tone=payload.tone,
        formality=payload.formality,
        reply_length=payload.reply_length,
        emoji_use=payload.emoji_use,
    )
    return PreviewShadowResponse(
        text=preview.text,
        generated=preview.generated,
        model_version=preview.model_version,
    )
