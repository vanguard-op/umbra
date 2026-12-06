"""Provider lifecycle webhook route (C-006)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path

from app.api.dependencies import LifecycleDep
from app.api.schemas import ProviderEventModel, ProviderWebhook, ProviderWebhookAck

router = APIRouter(tags=["Provider webhooks"])


@router.post(
    "/internal/v1/provider-webhooks/{provider}",
    response_model=ProviderWebhookAck,
    response_model_exclude_none=True,
    operation_id="receiveProviderWebhook",
)
async def receive_provider_webhook(
    payload: ProviderWebhook,
    webhooks: LifecycleDep,
    provider: Annotated[str, Path(pattern="^(google|microsoft|stripe)$")],
) -> ProviderWebhookAck:
    """Verify the provider signature and apply the lifecycle event once."""
    ack = await webhooks.receive(
        provider=provider,
        raw_body=payload.raw_body.encode("utf-8"),
        signature=payload.signature,
        received_at=payload.received_at,
    )
    return ProviderWebhookAck(
        accepted=ack.accepted,
        duplicate=ack.duplicate,
        event=ProviderEventModel.from_event(ack.event) if ack.event else None,
    )


__all__ = ["router"]
