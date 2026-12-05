"""HTTP surface for the admin safety slice (C-002; FEAT-011, FEAT-014).

Routes validate their payload at the boundary, delegate every decision to the
service, and return the response model the frozen contract declares. Public
staff-auth routes are throttled per address before any account lookup; case
routes require a staff role and the second-factor claim and are throttled per
principal. The router never commits.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials

from app.admin.dependencies import (
    AdminAuthServiceDep,
    AdminCaseServiceDep,
    require_case_reader,
    require_enforcer,
)
from app.admin.schemas import (
    AdminCaseDetail,
    AdminChallenge,
    AdminChallengeRequest,
    AdminHoldDecisionRequest,
    AdminReportResolutionRequest,
    AdminSessionRequest,
)
from app.conversations.schemas import MessageHoldModel
from app.gateway.dependencies import rate_limit
from app.gateway.principal import Principal, bearer_scheme
from app.identity.rate_limit import public_rate_limit
from app.identity.schemas import RefreshRequest, Session
from app.safety.schemas import ReportRead

router = APIRouter()

# NFR-019 asks for per-principal, per-route limits; the specification sets no
# universal budget, so the admin module supplies its own. Public routes are
# counted per address, authenticated routes per principal.
_challenge_limit = public_rate_limit("admin-auth-challenges", limit=10, window_seconds=60)
_session_limit = public_rate_limit("admin-auth-sessions", limit=10, window_seconds=60)
_refresh_limit = public_rate_limit("admin-auth-refresh", limit=20, window_seconds=60)
_read_limit = rate_limit(limit=120, window_seconds=60, scope="admin:cases:read")
_write_limit = rate_limit(limit=30, window_seconds=60, scope="admin:enforcement:write")

_staff = require_case_reader
_enforcer = require_enforcer

StaffPrincipalDep = Annotated[Principal, Depends(_staff)]
EnforcerPrincipalDep = Annotated[Principal, Depends(_enforcer)]
ReportId = Annotated[str, Path(min_length=1)]


@router.post(
    "/auth/challenges",
    response_model=AdminChallenge,
    status_code=202,
    operation_id="createAdminAuthChallenge",
    tags=["Admin Auth"],
    dependencies=[Depends(_challenge_limit)],
)
async def create_admin_auth_challenge(
    payload: AdminChallengeRequest,
    service: AdminAuthServiceDep,
) -> AdminChallenge:
    """Start staff sign-in and send a second-factor code (Screen 19, NFR-013)."""
    return await service.create_challenge(email=payload.email)


@router.post(
    "/auth/sessions",
    response_model=Session,
    response_model_exclude_none=True,
    status_code=201,
    operation_id="createAdminSession",
    tags=["Admin Auth"],
    dependencies=[Depends(_session_limit)],
)
async def create_admin_session(
    payload: AdminSessionRequest,
    service: AdminAuthServiceDep,
) -> Session:
    """Verify the staff second factor and issue a role-scoped session."""
    return await service.create_session(
        challenge_id=payload.challenge_id, code=payload.code
    )


@router.post(
    "/auth/refresh",
    response_model=Session,
    response_model_exclude_none=True,
    operation_id="refreshAdminSession",
    tags=["Admin Auth"],
    dependencies=[Depends(_refresh_limit)],
)
async def refresh_admin_session(
    payload: RefreshRequest,
    service: AdminAuthServiceDep,
) -> Session:
    """Rotate the staff refresh credential and return a new session."""
    return await service.refresh(refresh_token=payload.refresh_token)


@router.post(
    "/auth/sign-out",
    status_code=204,
    operation_id="signOutAdmin",
    tags=["Admin Auth"],
)
async def sign_out_admin(
    principal: StaffPrincipalDep,
    service: AdminAuthServiceDep,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
) -> Response:
    """Revoke the current staff session and its refresh credential."""
    if credentials is not None:
        await service.sign_out(
            access_token=credentials.credentials, principal=principal
        )
    return Response(status_code=204)


@router.get(
    "/reports/{reportId}",
    response_model=AdminCaseDetail,
    response_model_exclude_none=True,
    operation_id="getAdminReport",
    tags=["Admin Cases"],
    dependencies=[Depends(_read_limit)],
)
async def get_admin_report(
    reportId: ReportId,
    principal: StaffPrincipalDep,
    service: AdminCaseServiceDep,
) -> AdminCaseDetail:
    """Read one case with its thread, messages, actions, and accounts (Screen 21)."""
    return await service.get_case(report_id=reportId, actor=principal)


@router.post(
    "/reports/{reportId}/resolution",
    response_model=ReportRead,
    response_model_exclude_none=True,
    operation_id="resolveAdminReport",
    tags=["Admin Enforcement"],
    dependencies=[Depends(_write_limit)],
)
async def resolve_admin_report(
    reportId: ReportId,
    payload: AdminReportResolutionRequest,
    principal: EnforcerPrincipalDep,
    service: AdminCaseServiceDep,
) -> ReportRead:
    """Resolve or dismiss a case with a reason and an audit entry."""
    return await service.resolve(report_id=reportId, payload=payload, actor=principal)


@router.post(
    "/holds/{holdId}/decision",
    response_model=MessageHoldModel,
    response_model_exclude_none=True,
    operation_id="decideHold",
    tags=["Admin Enforcement"],
    dependencies=[Depends(_write_limit)],
)
async def decide_hold(
    holdId: Annotated[str, Path(min_length=1)],
    payload: AdminHoldDecisionRequest,
    principal: EnforcerPrincipalDep,
    service: AdminCaseServiceDep,
) -> MessageHoldModel:
    """Clear or block a held message with a reason and an audit entry."""
    return await service.decide_hold(hold_id=holdId, payload=payload, actor=principal)


__all__ = ["router"]
