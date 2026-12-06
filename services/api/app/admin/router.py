"""HTTP surface for the admin safety slice (C-002; FEAT-011, FEAT-014).

Routes validate their payload at the boundary, delegate every decision to the
service, and return the response model the frozen contract declares. Public
staff-auth routes are throttled per address before any account lookup; case
routes require a staff role and the second-factor claim and are throttled per
principal. The router never commits.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials

from app.admin.dependencies import (
    AdminAuthServiceDep,
    AdminCaseServiceDep,
    require_case_reader,
    require_enforcer,
)
from app.admin.schemas import (
    AdminActionRequest,
    AdminCaseDetail,
    AdminChallenge,
    AdminChallengeRequest,
    AdminHoldDecisionRequest,
    AdminMetrics,
    AdminReportQueueQuery,
    AdminReportResolutionRequest,
    AdminSessionRequest,
    AuditExport,
)
from app.audit.schemas import AuditEventPage, AuditEventRead, AuditQuery
from app.conversations.schemas import MessageHoldModel
from app.gateway.dependencies import rate_limit
from app.gateway.principal import Principal, bearer_scheme
from app.identity.rate_limit import public_rate_limit
from app.identity.schemas import RefreshRequest, Session, UserRead
from app.persistence.models.enums import (
    ActorRole,
    AuditTargetType,
    ReportCategory,
    ReportStatus,
)
from app.safety.schemas import ReportPage, ReportRead
from app.shadows.schemas import ShadowRead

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
    "/reports",
    response_model=ReportPage,
    operation_id="listAdminReports",
    tags=["Admin Cases"],
    dependencies=[Depends(_read_limit)],
)
async def list_admin_reports(
    principal: StaffPrincipalDep,
    service: AdminCaseServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    status_filter: Annotated[ReportStatus | None, Query(alias="status")] = None,
    category: Annotated[ReportCategory | None, Query()] = None,
) -> ReportPage:
    """Read the case queue, oldest first, filtered by state and category (Screen 20)."""
    query = AdminReportQueueQuery(
        cursor=cursor,
        limit=limit,
        status=status_filter,
        category=category,
    )
    return await service.list_reports(query=query)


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


@router.post(
    "/shadows/{shadowId}/suspension",
    response_model=ShadowRead,
    response_model_exclude_none=True,
    operation_id="suspendShadow",
    tags=["Admin Enforcement"],
    dependencies=[Depends(_write_limit)],
)
async def suspend_shadow(
    shadowId: Annotated[str, Path(min_length=1)],
    payload: AdminActionRequest,
    principal: EnforcerPrincipalDep,
    service: AdminCaseServiceDep,
) -> ShadowRead:
    """Stop a shadow from sending or acting, audited before the effect (Screen 21)."""
    return await service.suspend_shadow(
        shadow_id=shadowId, payload=payload, actor=principal
    )


@router.post(
    "/users/{userId}/suspension",
    response_model=UserRead,
    response_model_exclude_none=True,
    operation_id="suspendUser",
    tags=["Admin Enforcement"],
    dependencies=[Depends(_write_limit)],
)
async def suspend_user(
    userId: Annotated[str, Path(min_length=1)],
    payload: AdminActionRequest,
    principal: EnforcerPrincipalDep,
    service: AdminCaseServiceDep,
) -> UserRead:
    """Suspend an account, audited before the effect (Screen 21)."""
    return await service.suspend_user(
        user_id=userId, payload=payload, actor=principal
    )


@router.post(
    "/users/{userId}/warnings",
    response_model=AuditEventRead,
    status_code=201,
    operation_id="warnUser",
    tags=["Admin Enforcement"],
    dependencies=[Depends(_write_limit)],
)
async def warn_user(
    userId: Annotated[str, Path(min_length=1)],
    payload: AdminActionRequest,
    principal: EnforcerPrincipalDep,
    service: AdminCaseServiceDep,
) -> AuditEventRead:
    """Record an audited warning for an account (Screen 21)."""
    return await service.warn_user(user_id=userId, payload=payload, actor=principal)


@router.get(
    "/audit-events",
    response_model=AuditEventPage,
    operation_id="listAuditEvents",
    tags=["Admin Audit"],
    dependencies=[Depends(_read_limit)],
)
async def list_audit_events(
    principal: StaffPrincipalDep,
    service: AdminCaseServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    actor_role: Annotated[ActorRole | None, Query(alias="actorRole")] = None,
    action: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    target_type: Annotated[
        AuditTargetType | None, Query(alias="targetType")
    ] = None,
    from_at: Annotated[datetime | None, Query(alias="from")] = None,
    to_at: Annotated[datetime | None, Query(alias="to")] = None,
) -> AuditEventPage:
    """Read the privileged-action log newest first (Screen 22)."""
    query = AuditQuery(
        cursor=cursor,
        limit=limit,
        actor_role=actor_role,
        action=action,
        target_type=target_type,
        created_from=from_at,
        created_to=to_at,
    )
    return await service.list_audit_events(query=query)


@router.get(
    "/audit-events/export",
    response_model=AuditExport,
    operation_id="exportAuditEvents",
    tags=["Admin Audit"],
    dependencies=[Depends(_read_limit)],
)
async def export_audit_events(
    principal: EnforcerPrincipalDep,
    service: AdminCaseServiceDep,
    actor_role: Annotated[ActorRole | None, Query(alias="actorRole")] = None,
    action: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    target_type: Annotated[
        AuditTargetType | None, Query(alias="targetType")
    ] = None,
    from_at: Annotated[datetime | None, Query(alias="from")] = None,
    to_at: Annotated[datetime | None, Query(alias="to")] = None,
) -> AuditExport:
    """Export the filtered audit range as JSON, capped at 10,000 rows (Screen 22)."""
    query = AuditQuery(
        actor_role=actor_role,
        action=action,
        target_type=target_type,
        created_from=from_at,
        created_to=to_at,
    )
    return await service.export_audit_events(query=query)


@router.get(
    "/metrics",
    response_model=AdminMetrics,
    operation_id="getAdminMetrics",
    tags=["Admin Metrics"],
    dependencies=[Depends(_read_limit)],
)
async def get_admin_metrics(
    principal: StaffPrincipalDep,
    service: AdminCaseServiceDep,
) -> AdminMetrics:
    """Return the dashboard's open-case, hold, and failed-action counts (Screen 20)."""
    return await service.metrics()


__all__ = ["router"]
