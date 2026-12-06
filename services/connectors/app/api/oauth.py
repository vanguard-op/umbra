"""Provider consent start and callback routes (C-006, Flow 3, Screen 14)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.dependencies import OAuthFlowDep
from app.api.schemas import (
    AuthorizationHandoffModel,
    ConnectionAuthorizationRequest,
    GrantView,
    OAuthCallbackRequest,
    OAuthCallbackResult,
)

router = APIRouter(tags=["Authorization"])


@router.post(
    "/internal/v1/connections/authorizations",
    response_model=AuthorizationHandoffModel,
    response_model_exclude_none=True,
    status_code=201,
    operation_id="createConnectionAuthorization",
)
async def create_connection_authorization(
    payload: ConnectionAuthorizationRequest,
    flow: OAuthFlowDep,
) -> AuthorizationHandoffModel:
    """Start a provider consent flow and return its signed handoff."""
    handoff = await flow.start(
        owner_user_id=payload.owner_user_id,
        provider=payload.provider,
        callback_url=payload.callback_url,
    )
    return AuthorizationHandoffModel(
        authorizationUrl=handoff.authorization_url,
        expiresAt=handoff.expires_at,
    )


@router.post(
    "/internal/v1/connections/oauth/callbacks",
    response_model=OAuthCallbackResult,
    response_model_exclude_none=True,
    operation_id="completeConnectionAuthorization",
)
async def complete_connection_authorization(
    payload: OAuthCallbackRequest,
    flow: OAuthFlowDep,
) -> OAuthCallbackResult:
    """Consume the signed state once and record the grant."""
    outcome = await flow.complete(
        state=payload.state,
        code=payload.code,
        error=payload.error,
        error_description=payload.error_description,
    )
    return OAuthCallbackResult(
        outcome=outcome.outcome,
        connection=GrantView.from_record(outcome.connection) if outcome.connection else None,
        redirectUrl=outcome.redirect_url,
        detail=outcome.detail,
    )


__all__ = ["router"]
