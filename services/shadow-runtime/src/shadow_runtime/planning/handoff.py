"""Handoff decisions for FEAT-004 and the FEAT-005 policy boundary.

A shadow hands a thread back to its owner instead of sending a message when the
model refuses, a draft falls below the configured confidence, or the Policy
Engine blocks the action (FEAT-004, FEAT-005). The decision maps straight onto
the C-003 ``Handoff`` result and never carries message text or rule text.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from shadow_runtime.models.turns import Handoff


class HandoffReason(StrEnum):
    """The C-003 reasons a turn ends without a shadow message."""

    LOW_CONFIDENCE = "low_confidence"
    MODEL_REFUSAL = "model_refusal"
    POLICY_BLOCKED = "policy_blocked"
    OWNER_REQUESTED = "owner_requested"


@dataclass(frozen=True)
class HandoffDecision:
    """One decided handoff, ready to become the turn's typed result."""

    reason: HandoffReason
    confidence: float
    notify_owner: bool = True

    def to_handoff(self) -> Handoff:
        """Return the C-003 handoff payload."""
        return Handoff(reason=self.reason.value, notifyOwner=self.notify_owner)


def model_refusal() -> HandoffDecision:
    """Return the handoff FEAT-004 declares when the model refuses (FEAT-004)."""
    return HandoffDecision(reason=HandoffReason.MODEL_REFUSAL, confidence=0.0)


def low_confidence(confidence: float) -> HandoffDecision:
    """Return the handoff FEAT-004 declares when the draft is unsure (FEAT-004)."""
    return HandoffDecision(reason=HandoffReason.LOW_CONFIDENCE, confidence=confidence)


def policy_blocked(confidence: float) -> HandoffDecision:
    """Return the handoff FEAT-005 declares when the owner's rules say no."""
    return HandoffDecision(reason=HandoffReason.POLICY_BLOCKED, confidence=confidence)


def conversation_handoff(
    *, confidence: float, threshold: float, refused: bool = False
) -> HandoffDecision | None:
    """Return a handoff when a conversation turn cannot be delivered.

    Refusal wins over confidence: a refused generation carries no draft. A draft
    below ``threshold`` is handed back rather than sent (FEAT-004 fallback).
    """
    if refused:
        return model_refusal()
    if confidence < threshold:
        return low_confidence(confidence)
    return None
