"""HTTP surface for policy rules (C-001, FEAT-005, Screens 12 and 13).

Mounted by the gateway on ``/v1``; this module owns only the ``/policy-rules``
paths. Every handler returns a typed schema declared by ``response_model`` and
lets the service own the transaction; the router never commits.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from app.gateway.dependencies import get_current_principal
from app.gateway.principal import Principal
from app.gateway.rate_limit import rate_limit
from app.persistence.database import Database
from app.persistence.models.enums import ActionCategory, PolicyScopeType
from app.policy.repository import PolicyRepository
from app.policy.schemas import (
    CreatePolicyRuleRequest,
    PolicyRulePage,
    PolicyRuleRead,
    UpdatePolicyRuleRequest,
)
from app.policy.service import PolicyService

router = APIRouter(prefix="/policy-rules", tags=["Policy"])

# NFR-019 asks for per-principal, per-route limits; the specification sets no
# universal budget, so the policy module supplies its own.
_read_limit = rate_limit(limit=60, window_seconds=60, scope="policy-rules:read")
_write_limit = rate_limit(limit=30, window_seconds=60, scope="policy-rules:write")


async def get_policy_service(request: Request) -> AsyncIterator[PolicyService]:
    """Open one unit of work and hand the service its transactional store."""
    database: Database = request.app.state.database
    async with database.unit_of_work() as unit:
        yield PolicyService(PolicyRepository(unit.session))


@router.get(
    "",
    response_model=PolicyRulePage,
    operation_id="listPolicyRules",
    dependencies=[Depends(_read_limit)],
)
async def list_policy_rules(
    principal: Annotated[Principal, Depends(get_current_principal)],
    service: Annotated[PolicyService, Depends(get_policy_service)],
    scope_type: Annotated[PolicyScopeType | None, Query(alias="scopeType")] = None,
    action_category: Annotated[ActionCategory | None, Query(alias="actionCategory")] = None,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> PolicyRulePage:
    """List the owner's rules, including the seeded defaults, as a cursor page."""
    return await service.list_rules(
        principal.userId,
        scope_type=scope_type,
        action_category=action_category,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "",
    response_model=PolicyRuleRead,
    status_code=201,
    operation_id="createPolicyRule",
    dependencies=[Depends(_write_limit)],
)
async def create_policy_rule(
    payload: CreatePolicyRuleRequest,
    principal: Annotated[Principal, Depends(get_current_principal)],
    service: Annotated[PolicyService, Depends(get_policy_service)],
) -> PolicyRuleRead:
    """Create a rule that maps an action category and scope to a decision."""
    return await service.create_rule(principal.userId, payload)


@router.get(
    "/{ruleId}",
    response_model=PolicyRuleRead,
    operation_id="getPolicyRule",
    dependencies=[Depends(_read_limit)],
)
async def get_policy_rule(
    ruleId: str,
    principal: Annotated[Principal, Depends(get_current_principal)],
    service: Annotated[PolicyService, Depends(get_policy_service)],
) -> PolicyRuleRead:
    """Read one rule the caller owns."""
    return await service.get_rule(principal.userId, ruleId)


@router.patch(
    "/{ruleId}",
    response_model=PolicyRuleRead,
    operation_id="updatePolicyRule",
    dependencies=[Depends(_write_limit)],
)
async def update_policy_rule(
    ruleId: str,
    payload: UpdatePolicyRuleRequest,
    principal: Annotated[Principal, Depends(get_current_principal)],
    service: Annotated[PolicyService, Depends(get_policy_service)],
) -> PolicyRuleRead:
    """Update the rule; the actions module re-evaluates open approvals it affects."""
    return await service.update_rule(principal.userId, ruleId, payload)


@router.delete(
    "/{ruleId}",
    status_code=204,
    response_class=Response,
    operation_id="deletePolicyRule",
    dependencies=[Depends(_write_limit)],
)
async def delete_policy_rule(
    ruleId: str,
    principal: Annotated[Principal, Depends(get_current_principal)],
    service: Annotated[PolicyService, Depends(get_policy_service)],
) -> Response:
    """Delete a rule and restore the broader default for its scope."""
    await service.delete_rule(principal.userId, ruleId)
    return Response(status_code=204)
