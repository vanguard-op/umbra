"""HTTP surfaces for actions and approvals (C-001; FEAT-007, Screens 8 and 15).

``router`` is the owner surface mounted under ``/v1`` and owns the ``/actions``
and ``/approvals`` paths. Every handler returns a typed schema declared by
``response_model`` and lets the service own the transaction; the router never
commits. Execution and undo are Phase 2 and are not declared here.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import JSONResponse

from app.actions.dependencies import ActionServiceDep
from app.actions.schemas import (
    ActionModel,
    ActionPage,
    ApprovalDecision,
    ApprovalPage,
    DecideApprovalRequest,
)
from app.gateway.dependencies import (
    Principal,
    get_current_principal,
    get_idempotency_store,
    rate_limit,
    require_idempotency_key,
)
from app.gateway.idempotency import IdempotencyStore, request_fingerprint
from app.identity.dependencies import require_active_account
from app.persistence.models.enums import ActionClass, ActionStatus, ApprovalStatus

router = APIRouter()

# NFR-019 asks for per-principal, per-route limits; the specification sets no
# universal budget, so the module supplies its own.
_read_limit = rate_limit(limit=120, window_seconds=60, scope="actions:read")
_write_limit = rate_limit(limit=30, window_seconds=60, scope="approvals:write")

PrincipalDep = Annotated[Principal, Depends(get_current_principal)]
IdempotencyDep = Annotated[IdempotencyStore, Depends(get_idempotency_store)]
IdempotencyKeyDep = Annotated[str, Depends(require_idempotency_key)]


@router.get(
    "/actions",
    response_model=ActionPage,
    operation_id="listActions",
    tags=["Actions"],
    dependencies=[Depends(_read_limit)],
)
async def list_actions(
    principal: PrincipalDep,
    service: ActionServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    status_filter: Annotated[list[ActionStatus] | None, Query(alias="status")] = None,
    category: Annotated[ActionClass | None, Query()] = None,
    from_at: Annotated[datetime | None, Query(alias="from")] = None,
    to_at: Annotated[datetime | None, Query(alias="to")] = None,
) -> ActionPage:
    """List the caller's action log, newest first (Screen 15)."""
    return await service.list_actions(
        owner_user_id=principal.userId,
        statuses=status_filter,
        category=category,
        from_at=from_at,
        to_at=to_at,
        cursor=cursor,
        limit=limit,
    )


@router.get(
    "/actions/{actionId}",
    response_model=ActionModel,
    operation_id="getAction",
    tags=["Actions"],
    dependencies=[Depends(_read_limit)],
)
async def get_action(
    actionId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ActionServiceDep,
) -> ActionModel:
    """Read one owned action, including its policy decision and external reference."""
    return await service.get_action(owner_user_id=principal.userId, action_id=actionId)


@router.get(
    "/approvals",
    response_model=ApprovalPage,
    operation_id="listApprovals",
    tags=["Approvals"],
    dependencies=[Depends(_read_limit)],
)
async def list_approvals(
    principal: PrincipalDep,
    service: ActionServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    status_filter: Annotated[ApprovalStatus | None, Query(alias="status")] = None,
    action_id: Annotated[str | None, Query(alias="actionId", max_length=36)] = None,
) -> ApprovalPage:
    """List approvals with their proposed actions, newest first (Screens 6 and 8)."""
    return await service.list_approvals(
        owner_user_id=principal.userId,
        status=status_filter,
        action_id=action_id,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "/approvals/{approvalId}/decision",
    response_model=ApprovalDecision,
    operation_id="decideApproval",
    tags=["Approvals"],
    dependencies=[Depends(_write_limit), Depends(require_active_account)],
)
async def decide_approval(
    approvalId: Annotated[str, Path(min_length=1)],
    payload: DecideApprovalRequest,
    principal: PrincipalDep,
    service: ActionServiceDep,
    idempotency_key: IdempotencyKeyDep,
    idempotency: IdempotencyDep,
) -> ApprovalDecision | JSONResponse:
    """Approve, edit, or deny one approval; the first decision wins (Screen 8)."""
    fingerprint = request_fingerprint(
        {
            "approvalId": approvalId,
            "status": payload.status,
            "note": payload.note,
            "edits": (
                None
                if payload.edits is None
                else payload.edits.model_dump(mode="json", exclude_none=True)
            ),
        }
    )
    replay = await idempotency.begin(idempotency_key, fingerprint)
    if replay is not None:
        return JSONResponse(
            content=replay.body,
            status_code=replay.status_code,
            headers=replay.headers,
        )
    try:
        result = await service.decide_approval(
            owner_user_id=principal.userId,
            approval_id=approvalId,
            payload=payload,
        )
    except Exception:
        await idempotency.abort(idempotency_key, fingerprint)
        raise
    await idempotency.complete(
        idempotency_key,
        fingerprint,
        status_code=200,
        body=result.model_dump(mode="json"),
    )
    return result


__all__ = ["router"]
