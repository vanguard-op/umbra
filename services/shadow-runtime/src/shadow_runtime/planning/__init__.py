"""Action-plan assembly and handoff decisions for FEAT-004 and FEAT-006.

A planning turn emits an ``Action``-shaped proposal gated by the Policy Engine;
a conversation turn hands the thread back when the model refuses, the draft is
unsure, or the owner's rules block the action. The runtime never executes an
action and never writes a domain record.
"""

from shadow_runtime.planning.actions import (
    PlanningOutcome,
    apply_policy_decision,
    build_proposal,
    fail_closed,
)
from shadow_runtime.planning.handoff import (
    HandoffDecision,
    HandoffReason,
    conversation_handoff,
    low_confidence,
    model_refusal,
    policy_blocked,
)
from shadow_runtime.planning.policy import PlanningContext, plan_action

__all__ = [
    "HandoffDecision",
    "HandoffReason",
    "PlanningContext",
    "PlanningOutcome",
    "apply_policy_decision",
    "build_proposal",
    "conversation_handoff",
    "fail_closed",
    "low_confidence",
    "model_refusal",
    "plan_action",
    "policy_blocked",
]
