"""Action-plan assembly for FEAT-006 and the FEAT-005 ask handoff.

A planning turn turns one validated draft into an ``Action``-shaped proposal.
Nothing here executes: the Action Executor reads the stored proposal and the
Policy Engine decision. A proposal starts closed (approval required) and is only
cleared by an ``allow`` decision, so a missing or unreadable decision never
becomes an executable action.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from shadow_runtime.models.domain import PolicyDecisionResponse
from shadow_runtime.models.entities import ActionVersion
from shadow_runtime.models.turns import ActionProposal
from shadow_runtime.planning.handoff import HandoffDecision, policy_blocked
from shadow_runtime.tools.handlers import ToolProposal


@dataclass(frozen=True)
class PlanningOutcome:
    """One planning turn's proposal or its handoff."""

    confidence: float
    proposal: ActionProposal | None = None
    handoff: HandoffDecision | None = None
    policy_decision_id: str | None = None


def build_proposal(
    tool: ToolProposal, *, created_at: datetime | None = None
) -> ActionProposal:
    """Return the proposal for one admitted tool, closed until policy answers.

    The proposed version is the immutable snapshot the executor records as
    ``Action.versions[0]``: the description, the category parameters, and the
    cost the owner sees (C-003 revision 2). The runtime never emits an approved
    version.
    """
    version = ActionVersion(
        versionNumber=1,
        source="proposed",
        description=tool.description,
        parameters=tool.parameters,
        costCents=tool.costCents,
        createdAt=created_at or datetime.now(UTC),
    )
    return ActionProposal(
        category=tool.category,
        targetService=tool.targetService,
        riskLevel=tool.riskLevel,
        reversible=tool.reversible,
        approvalRequired=True,
        proposedVersion=version,
    )


def apply_policy_decision(
    proposal: ActionProposal,
    decision: PolicyDecisionResponse,
    *,
    confidence: float,
) -> PlanningOutcome:
    """Apply allow, ask, or block to one proposal (FEAT-005).

    ``block`` hands the thread back with a policy handoff and no proposal;
    ``ask`` keeps the proposal and requires an Approval; ``allow`` clears the
    approval requirement.
    """
    if decision.decision == "block":
        return PlanningOutcome(
            confidence=confidence,
            handoff=policy_blocked(confidence),
            policy_decision_id=decision.decisionId,
        )
    return PlanningOutcome(
        confidence=confidence,
        proposal=proposal.model_copy(
            update={"approvalRequired": decision.decision != "allow"}
        ),
        policy_decision_id=decision.decisionId,
    )


def fail_closed(
    proposal: ActionProposal, *, decision_id: str, confidence: float
) -> PlanningOutcome:
    """Keep a proposal unterminated when its decision cannot be read (FEAT-005)."""
    return PlanningOutcome(
        confidence=confidence,
        proposal=proposal,
        policy_decision_id=decision_id,
    )
