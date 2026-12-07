"""HTTP surface for connected accounts (C-001; FEAT-006, Screen 14).

``listConnections`` returns the owner's grants without ``tokenRef``.
``createConnectionAuthorization`` asks the connector for the system-browser
consent URL; the callback and vault write happen outside this JSON surface.
``revokeConnection`` asks the connector to revoke the grant and delete its vault
reference, then returns 204. Every route is owner-scoped by the bearer principal
and refused for a pending account until its age attestation is recorded
(FEAT-001).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response

from app.connections.dependencies import ConnectionServiceDep
from app.connections.schemas import (
    ConnectionAuthorization,
    ConnectionPage,
    CreateConnectionAuthorizationRequest,
)
from app.gateway.dependencies import Principal, rate_limit
from app.gateway.principal import require_roles
from app.identity.dependencies import require_active_account
from app.persistence.models.enums import UserRole

router = APIRouter()

_owner = require_roles(UserRole.USER)
OwnerDep = Annotated[Principal, Depends(_owner)]

# NFR-019 asks for per-principal, per-route limits; the specification sets no
# universal budget, so the module supplies its own.
_read_limit = rate_limit(limit=120, window_seconds=60, scope="connections:read")
_write_limit = rate_limit(limit=30, window_seconds=60, scope="connections:write")


@router.get(
    "/connections",
    response_model=ConnectionPage,
    operation_id="listConnections",
    tags=["Connections"],
    dependencies=[Depends(_read_limit), Depends(require_active_account)],
)
async def list_connections(
    principal: OwnerDep,
    service: ConnectionServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ConnectionPage:
    """List the owner's Google and Microsoft grants, newest first."""
    return await service.list_connections(
        owner_user_id=principal.userId,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "/connections/authorizations",
    response_model=ConnectionAuthorization,
    status_code=201,
    operation_id="createConnectionAuthorization",
    tags=["Connections"],
    dependencies=[Depends(_write_limit), Depends(require_active_account)],
)
async def create_connection_authorization(
    payload: CreateConnectionAuthorizationRequest,
    principal: OwnerDep,
    service: ConnectionServiceDep,
) -> ConnectionAuthorization:
    """Ask the connector for the provider consent URL (Screen 14)."""
    return await service.create_authorization(
        owner_user_id=principal.userId, provider=payload.provider
    )


@router.delete(
    "/connections/{connectionId}",
    status_code=204,
    response_class=Response,
    operation_id="revokeConnection",
    tags=["Connections"],
    dependencies=[Depends(_write_limit), Depends(require_active_account)],
)
async def revoke_connection(
    connectionId: Annotated[str, Path(min_length=1)],
    principal: OwnerDep,
    service: ConnectionServiceDep,
) -> Response:
    """Revoke one owned grant so dependent actions stop (FEAT-006)."""
    await service.revoke_connection(
        owner_user_id=principal.userId,
        connection_id=connectionId,
    )
    return Response(status_code=204)


__all__ = ["router"]
