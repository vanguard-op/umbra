"""Intake: refuse a thread that cannot take this turn.

A turn runs only on an ``active`` thread (C-003 revision 1, FEAT-003, FEAT-010).
When the C-005 thread context carries the shadow consent scope, a ``shadow_shadow``
thread with withdrawn consent is refused before any model or memory call. When it
does not carry it, the API Gateway has already enforced friendship consent and
the active status is the runtime's gate.
"""

from __future__ import annotations

from shadow_runtime.errors import ConfigurationError, ConsentWithdrawn, InactiveThread
from shadow_runtime.models.entities import ThreadView
from shadow_runtime.models.turns import TurnRequest


def check_intake(request: TurnRequest, view: ThreadView) -> None:
    """Apply the intake gates and raise a typed failure when one fails."""
    if view.thread.id != request.threadId:
        raise ConfigurationError("The Conversation Service returned another thread.")
    if view.thread.status != "active":
        raise InactiveThread("The thread is not active.")
    if view.thread.kind == "shadow_shadow" and view.shadowConsent == "none":
        raise ConsentWithdrawn("Shadow consent is not current for this thread.")
