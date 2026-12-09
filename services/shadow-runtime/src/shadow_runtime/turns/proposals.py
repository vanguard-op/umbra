"""Thread proposal planning for an owner-shadow intent turn (FEAT-004).

The model selects one friend the C-005 thread context listed and writes the
opening message. This module resolves that friend against the candidates, reads
the contact policy decision for the friendship scope, and returns the C-003
thread proposal. It never creates a thread, sends a message, or records a
proposal: the Conversation Service persists the proposal and gates the send
(C-003 revision 9, C-001 revision 21, Screen 8, Flow 12).
"""

from __future__ import annotations

from dataclasses import dataclass

from shadow_runtime.clients import (
    MalformedUpstream,
    PolicyClient,
    ServiceUnavailable,
    UpstreamRejected,
)
from shadow_runtime.errors import (
    DependencyUnavailable,
    ModelUnavailable,
    RateLimited,
)
from shadow_runtime.models.capabilities import ConversationDraft
from shadow_runtime.models.domain import (
    PolicyDecisionRequest,
    PolicyDecisionResponse,
    PolicyDecisionScope,
    ProposedAction,
)
from shadow_runtime.models.entities import FriendCandidate
from shadow_runtime.models.turns import ThreadProposal
from shadow_runtime.planning.handoff import HandoffDecision, low_confidence
from shadow_runtime.turns.context import AssembledContext


@dataclass(frozen=True)
class ThreadProposalOutcome:
    """One planned proposal or the handoff that replaced it."""

    confidence: float
    proposal: ThreadProposal | None = None
    handoff: HandoffDecision | None = None
    policy_decision_id: str | None = None


async def plan_thread_proposal(
    *,
    draft: ConversationDraft,
    context: AssembledContext,
    policy: PolicyClient,
    confidence_threshold: float,
) -> ThreadProposalOutcome:
    """Resolve a draft's proposal to a candidate and read the contact decision.

    A proposal is allowed only on the owner's shadow conversation and only for a
    friend the context listed (C-003 revision 9). The consent state carried in
    the result is the one the candidate was read with, so Screen 8 can show the
    consent-none state; the send re-checks it live (C-001 revision 21).
    """
    selected = draft.threadProposal
    if selected is None:  # pragma: no cover - the caller checks the draft shape
        raise ModelUnavailable("The conversation draft carried no thread proposal.")

    if context.thread.thread.kind != "owner_shadow":
        # A friend thread already has its one friend; a second thread is not a
        # reply to that conversation.
        raise ModelUnavailable("A friend thread turn cannot propose another thread.")

    if draft.confidence < confidence_threshold:
        return ThreadProposalOutcome(
            confidence=draft.confidence,
            handoff=low_confidence(draft.confidence),
        )

    candidate = _candidate_for(context, selected.recipientUserId)
    if candidate is None:
        # The model may name only a listed friend; an unknown identifier is an
        # output outside the contract, never a fabricated friendship.
        raise ModelUnavailable("The model proposed a friend the context did not list.")

    decision = await _request_contact_decision(policy, context, candidate)
    return ThreadProposalOutcome(
        confidence=draft.confidence,
        proposal=ThreadProposal(
            friendshipId=candidate.friendshipId,
            recipientUserId=candidate.recipientUserId,
            draftBody=selected.draftBody,
            shadowConsent=candidate.shadowConsent,
        ),
        policy_decision_id=decision.decisionId,
    )


def _candidate_for(
    context: AssembledContext, recipient_user_id: str
) -> FriendCandidate | None:
    """Return the listed candidate the draft names, or ``None``."""
    for candidate in context.thread.friendCandidates:
        if candidate.recipientUserId == recipient_user_id:
            return candidate
    return None


async def _request_contact_decision(
    policy: PolicyClient,
    context: AssembledContext,
    candidate: FriendCandidate,
) -> PolicyDecisionResponse:
    """Ask the Policy Engine about contact with one candidate.

    The request uses the relationship and group scope the candidate carried, so
    a relationship- or group-scoped messaging rule applies. The runtime never
    resolves the rule itself and never infers a scope the context omitted.
    """
    owner_user_id = context.thread.ownerUserId
    shadow_id = context.thread.shadowId
    if owner_user_id is None or shadow_id is None:
        raise ModelUnavailable("The thread context carries no owner for a proposal.")

    request = PolicyDecisionRequest(
        ownerUserId=owner_user_id,
        actorShadowId=shadow_id,
        threadId=context.thread.thread.id,
        scope=PolicyDecisionScope(
            friendshipId=candidate.friendshipId,
            groupIds=list(candidate.groupIds),
        ),
        proposedAction=ProposedAction(
            category="messaging",
            targetService="none",
            description=f"Open a shadow thread with {candidate.recipientDisplayName}",
            riskLevel="low",
            costCents=0,
        ),
    )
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