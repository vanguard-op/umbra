"""Policy-gated action planning for FEAT-006 and the FEAT-005 ask path.

The planning capability reads one validated draft, shapes it into the catalog
call for its Action class, and asks the Policy Engine for a decision before a
proposal leaves the runtime. The runtime never resolves a rule and never
executes an action; an ``ask`` result returns an approval-required proposal and
a ``block`` result returns a policy handoff.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from shadow_runtime.clients import (
    MalformedUpstream,
    PolicyClient,
    ServiceUnavailable,
    UpstreamRejected,
)
from shadow_runtime.errors import (
    DependencyUnavailable,
    MalformedRequest,
    ModelUnavailable,
    RateLimited,
)
from shadow_runtime.models.capabilities import ActionPlanDraft
from shadow_runtime.models.domain import (
    PolicyDecisionRequest,
    PolicyDecisionResponse,
    PolicyDecisionScope,
    ProposedAction,
)
from shadow_runtime.planning.actions import (
    PlanningOutcome,
    apply_policy_decision,
    build_proposal,
    fail_closed,
)
from shadow_runtime.planning.handoff import low_confidence
from shadow_runtime.tools import ToolCallRejected, ToolDispatcher


@dataclass(frozen=True)
class PlanningContext:
    """The thread facts a planning turn needs, without importing the turn layer."""

    thread_id: str
    owner_user_id: str | None
    shadow_id: str | None
    friendship_id: str | None = None
    group_ids: list[str] = field(default_factory=list)
    policy_decision_id: str | None = None


async def plan_action(
    *,
    draft: ActionPlanDraft,
    context: PlanningContext,
    policy: PolicyClient,
    tools: ToolDispatcher,
    confidence_threshold: float,
) -> PlanningOutcome:
    """Turn one validated draft into a policy-gated proposal or a handoff."""
    if draft.confidence < confidence_threshold:
        return PlanningOutcome(
            confidence=draft.confidence, handoff=low_confidence(draft.confidence)
        )

    try:
        tool = tools.dispatch(
            tools.call_for_action(
                category=draft.category,
                target_service=draft.targetService,
                description=draft.description,
                risk_level=draft.riskLevel,
                reversible=draft.reversible,
                cost_cents=draft.costCents,
                parameters=draft.parameters.model_dump(mode="json", exclude_none=True),
            )
        )
    except ToolCallRejected as exc:
        # A rejected call is a model output outside its declared shape; its
        # arguments never enter the error, log, or turn result.
        raise ModelUnavailable("The model proposed an action outside the tool catalog.") from exc

    proposal = build_proposal(tool)
    if context.owner_user_id and context.shadow_id:
        decision = await _request_decision(
            policy,
            _decision_request(
                draft,
                context,
                owner_user_id=context.owner_user_id,
                actor_shadow_id=context.shadow_id,
            ),
        )
        return apply_policy_decision(proposal, decision, confidence=draft.confidence)

    # The context carries a decision identifier but C-005 offers no lookup by id,
    # so the runtime cannot read its value; fail closed with an approval
    # requirement rather than proposing an action with no policy basis.
    decision_id = context.policy_decision_id
    if decision_id is None:
        raise MalformedRequest(
            "Action planning requires a policy decision for the proposed action."
        )
    return fail_closed(proposal, decision_id=decision_id, confidence=draft.confidence)


def _decision_request(
    draft: ActionPlanDraft,
    context: PlanningContext,
    *,
    owner_user_id: str,
    actor_shadow_id: str,
) -> PolicyDecisionRequest:
    return PolicyDecisionRequest(
        ownerUserId=owner_user_id,
        actorShadowId=actor_shadow_id,
        threadId=context.thread_id,
        scope=_policy_scope(context.friendship_id, context.group_ids),
        proposedAction=ProposedAction(
            category=draft.category,
            targetService=draft.targetService,
            description=draft.description,
            riskLevel=draft.riskLevel,
            costCents=draft.costCents,
        ),
    )


async def _request_decision(
    policy: PolicyClient, request: PolicyDecisionRequest
) -> PolicyDecisionResponse:
    """Ask for one decision and map a typed failure to its C-003 class."""
    try:
        return await policy.request_decision(request)
    except UpstreamRejected as exc:
        if exc.status == 429 or exc.code == "rate_limited":
            raise RateLimited(
                "The Policy Engine is rate limited.", retry_after=exc.retry_after
            ) from exc
        raise DependencyUnavailable("The Policy Engine rejected the turn.") from exc
    except (ServiceUnavailable, MalformedUpstream) as exc:
        raise DependencyUnavailable("The Policy Engine is unavailable.") from exc


def _policy_scope(
    friendship_id: str | None, group_ids: list[str]
) -> PolicyDecisionScope | None:
    """Carry the scope the thread context supplied; never infer one (C-005 rev 2)."""
    if friendship_id is None and not group_ids:
        return None
    return PolicyDecisionScope(friendshipId=friendship_id, groupIds=list(group_ids))
