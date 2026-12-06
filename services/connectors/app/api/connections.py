"""Grant read and revocation routes (C-006, Screen 14).

A read returns connection metadata only. A revoke goes through the same
revocation path as a provider notification and is safe to retry.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response

from app.api.dependencies import ConnectionsDep, RevocationDep
from app.api.schemas import GrantList, GrantView
from app.problems import ProblemError

router = APIRouter(tags=["Grants"])


@router.get(
    "/internal/v1/connections",
    response_model=GrantList,
    response_model_exclude_none=True,
    operation_id="listConnections",
)
async def list_connections(
    connections: ConnectionsDep,
    user_id: Annotated[str, Query(alias="userId", min_length=1)],
    provider: Annotated[
        str | None, Query(pattern="^(google|microsoft|stripe)$")
    ] = None,
) -> GrantList:
    """List an owner's grants, including revoked grants retained for the log."""
    rows = await connections.list_for_owner(user_id=user_id, provider=provider)
    return GrantList(items=[GrantView.from_record(row) for row in rows])


@router.get(
    "/internal/v1/connections/{connectionId}",
    response_model=GrantView,
    response_model_exclude_none=True,
    operation_id="getConnection",
)
async def get_connection(
    connections: ConnectionsDep,
    connection_id: Annotated[str, Path(alias="connectionId", min_length=1)],
) -> GrantView:
    """Read one grant's metadata."""
    record = await connections.get(connection_id)
    if record is None:
        raise ProblemError(status=404, code="not_found", detail="The connection was not found.")
    return GrantView.from_record(record)


@router.delete(
    "/internal/v1/connections/{connectionId}",
    status_code=204,
    response_class=Response,
    operation_id="revokeConnection",
)
async def revoke_connection(
    connections: ConnectionsDep,
    revocation: RevocationDep,
    connection_id: Annotated[str, Path(alias="connectionId", min_length=1)],
) -> Response:
    """Revoke a grant and delete its vault reference (NFR-035)."""
    record = await revocation.revoke(connection_id, reason="owner_revoked")
    if record is None:
        raise ProblemError(status=404, code="not_found", detail="The connection was not found.")
    return Response(status_code=204)
