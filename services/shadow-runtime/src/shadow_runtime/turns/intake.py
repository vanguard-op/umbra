"""Intake: refuse a thread that cannot take this turn.

A turn runs only on an ``active`` thread. On a ``shadow_shadow`` thread the
recipient's current shadow consent must also be present; a missing or withdrawn
consent is refused before any model or memory call (FEAT-003, FEAT-010, C-003).
"""

from __future__ import annotations

from shadow_runtime.errors import ConfigurationError, ConsentWithdrawn
from shadow_runtime.models.entities import ThreadView
from shadow_runtime.models.turns import TurnRequest


def check_intake(request: TurnRequest, view: ThreadView) -> None:
    """Apply the intake gates and raise a typed failure when one fails."""
    if view.thread.id != request.threadId:
        raise ConfigurationError("The Conversation Service returned another thread.")
    if view.thread.status != "active":
        raise ConsentWithdrawn("The thread is not active.")
    if view.thread.kind == "shadow_shadow" and view.shadowConsent in {None, "none"}:
        raise ConsentWithdrawn("Shadow consent is not current for this thread.")
