"""Per-thread session state.

State is JSON keyed by ``threadId``. It holds identifiers, turn counters, and
version stamps only; message text and memory content never enter session state
or Redis keys (``services/shadow-runtime/AGENTS.md``).
"""

from __future__ import annotations

from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from shadow_runtime.models.turns import VersionStamps

STATE_VERSION = 1


class SessionState(BaseModel):
    """The JSON body stored under one thread's session key."""

    model_config = ConfigDict(extra="forbid")

    stateVersion: int = Field(default=STATE_VERSION, ge=1)
    threadId: str = Field(min_length=1)
    turnCount: int = Field(default=0, ge=0)
    lastTurnId: str | None = None
    lastTurnAt: AwareDatetime | None = None
    versionStamps: VersionStamps | None = None

    @classmethod
    def new(cls, thread_id: str) -> SessionState:
        """Create the first session for a thread."""
        return cls(threadId=thread_id)

    def record_turn(self, *, turn_id: str, at: datetime, stamps: VersionStamps) -> None:
        """Advance the counters and stamps after a completed turn."""
        self.turnCount += 1
        self.lastTurnId = turn_id
        self.lastTurnAt = at
        self.versionStamps = stamps


class SessionStateError(Exception):
    """The stored session cannot be read by this runtime version."""
