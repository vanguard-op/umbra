"""Action module: proposals, approvals, decisions, and the action log.

Implements FEAT-007's Phase 1 slice over C-001: a shadow proposal is recorded as
an Action, a policy ``ask`` (or a high-risk plan) creates an Approval with the
matching rule's expiry, the owner lists approvals, and the first approve or deny
wins. No connector call and no execution happen in this phase. The gateway mounts
``router`` under ``/v1``.
"""

from __future__ import annotations

from app.actions.events import ActionAnalytics
from app.actions.router import router
from app.actions.service import (
    ActionApprovalReader,
    ActionProposalInput,
    ActionProposalRecorder,
    ActionService,
    ProposalResult,
    proposal_idempotency_key,
)

__all__ = [
    "ActionAnalytics",
    "ActionApprovalReader",
    "ActionProposalInput",
    "ActionProposalRecorder",
    "ActionService",
    "ProposalResult",
    "proposal_idempotency_key",
    "router",
]
