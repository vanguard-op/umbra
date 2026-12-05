"""HTTP surfaces for policy (C-001, C-005, FEAT-005, Screens 12 and 13).

``router`` is the owner surface mounted on ``/v1`` and owns only the
``/policy-rules`` paths. ``internal_router`` is the private C-005 boundary the
Shadow Runtime calls; it is mounted at the application root, never under ``/v1``.
Every handler returns a typed schema declared by ``response_model`` and lets the
service own the transaction; the router never commits.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.gateway.dependencies import get_current_principal
from app.gateway.principal import Principal
from app.gateway.rate_limit import rate_limit
from app.gateway.redis import get_redis
from app.persistence.database import Database
from app.persistence.models.enums import ActionCategory, PolicyScopeType
from app.policy.problem import PolicyDecisionRoute, PolicyProblem
from app.policy.repository import PolicyRepository
from app.policy.schemas import (
    CreatePolicyRuleRequest,
    DomainProblem,
    PolicyDecisionRequest,
    PolicyDecisionResponse,
    PolicyRulePage,
    PolicyRuleRead,
    UpdatePolicyRuleRequest,
)
from app.policy.service import PolicyService

router = APIRouter(prefix="/policy-rules", tags=["Policy"])

# C-005: private service-network boundary. It is never included in ``router``, so
# the public owner and recipient surface cannot reach it (C-005 transport note).
internal_router = APIRouter(
    prefix="/internal/v1",
    tags=["Policy decision"],
    route_class=PolicyDecisionRoute,
)

# The contract declares 429 but sets no internal budget; the module supplies one.
_DECISION_LIMIT = 60
_DECISION_WINDOW_SECONDS = 60
_DECISION_LIMIT_PREFIX = "ratelimit:policy-decisions:"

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


async def _decision_rate_limit(
    payload: PolicyDecisionRequest,
    redis: Annotated[Redis, Depends(get_redis)],
) -> None:
    """Throttle internal decisions per owner and route (NFR-019, C-005).

    The caller is a service on the private network, not a bearer principal, so
    the counter is keyed by the owner named in the validated body.
    """
    key = f"{_DECISION_LIMIT_PREFIX}{payload.owner_user_id}"
    try:
        pipeline = redis.pipeline()
        pipeline.incr(key)
        pipeline.ttl(key)
        count, ttl = await pipeline.execute()
        if ttl < 0:
            await redis.expire(key, _DECISION_WINDOW_SECONDS)
            ttl = _DECISION_WINDOW_SECONDS
    except RedisError as exc:
        # The counter store is a dependency of this boundary; fail closed rather
        # than letting an unthrottled call through.
        raise PolicyProblem.dependency_unavailable() from exc
    if count > _DECISION_LIMIT:
        raise PolicyProblem.rate_limited(retry_after=int(ttl))


@internal_router.post(
    "/policy-decisions",
    response_model=PolicyDecisionResponse,
    response_model_exclude_none=True,
    operation_id="requestPolicyDecision",
    dependencies=[Depends(_decision_rate_limit)],
    responses={
        400: {
            "description": "The request does not match the declared shape.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
        429: {
            "description": "The caller exceeded the decision rate limit.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
        503: {
            "description": "The policy rule store could not answer.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
    },
)
async def request_policy_decision(
    payload: PolicyDecisionRequest,
    service: Annotated[PolicyService, Depends(get_policy_service)],
) -> PolicyDecisionResponse:
    """Evaluate one proposed action and return allow, ask, or block (C-005).

    The engine reads the current rule set and creates no Approval or domain
    record. A rule-store outage raises ``dependency_unavailable`` and is never
    answered with allow.
    """
    return await service.decide(payload)
