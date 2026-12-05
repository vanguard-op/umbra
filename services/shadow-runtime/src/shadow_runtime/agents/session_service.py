"""Redis-backed ADK session service.

ADK needs a session for each runner invocation. This service persists the
session's identifiers, state, and update time only; event history stays in
memory for the invocation and is never written to Redis. Conversation history
belongs to the Conversation Service, and message text never enters a Redis key
or value (``services/shadow-runtime/AGENTS.md``).
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

from google.adk.events import Event
from google.adk.sessions import BaseSessionService, Session
from google.adk.sessions.base_session_service import (
    GetSessionConfig,
    ListSessionsResponse,
)
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from shadow_runtime.sessions.store import RedisProtocol

AGENT_SESSION_PREFIX = "shadow:agent:"

# Session state holds identifiers, turn counters, and version stamps only. ADK
# context lives in the request content for one turn, never in persisted state.
_ALLOWED_STATE_KEYS = frozenset(
    {
        "stateVersion",
        "threadId",
        "turnCount",
        "lastTurnId",
        "lastTurnAt",
        "versionStamps",
    }
)


class _StoredAgentSession(BaseModel):
    """The persisted shape; deliberately carries no event history."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    app_name: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    state: dict[str, Any] = Field(default_factory=dict)
    last_update_time: float = Field(ge=0)


class RedisAgentSessionService(BaseSessionService):
    """Persist ADK session metadata under identifier-only Redis keys."""

    def __init__(
        self,
        redis: RedisProtocol,
        *,
        ttl_seconds: int,
        app_name: str = "umbra-shadow-runtime",
    ) -> None:
        self.redis = redis
        self.ttl_seconds = ttl_seconds
        self.app_name = app_name

    async def create_session(
        self,
        *,
        app_name: str,
        user_id: str,
        state: dict[str, Any] | None = None,
        session_id: str | None = None,
    ) -> Session:
        """Create and persist one session without any event history."""
        session = Session(
            id=session_id or uuid.uuid4().hex,
            app_name=app_name,
            user_id=user_id,
            state=dict(state or {}),
            events=[],
            last_update_time=time.time(),
        )
        await self._persist(session)
        return session

    async def get_session(
        self,
        *,
        app_name: str,
        user_id: str,
        session_id: str,
        config: GetSessionConfig | None = None,
    ) -> Session | None:
        """Load one session; a missing key returns ``None`` as ADK expects."""
        del config  # No event history is persisted, so no recent-event filter applies.
        raw = await self.redis.get(_key(app_name, user_id, session_id))
        if raw is None:
            return None
        try:
            stored = _StoredAgentSession.model_validate_json(raw)
        except ValidationError:
            return None
        return Session(
            id=stored.id,
            app_name=stored.app_name,
            user_id=stored.user_id,
            state=stored.state,
            events=[],
            last_update_time=stored.last_update_time,
        )

    async def list_sessions(
        self, *, app_name: str, user_id: str | None = None
    ) -> ListSessionsResponse:
        """List persisted sessions, oldest update first, when scanning is available."""
        scanner = getattr(self.redis, "scan_iter", None)
        if scanner is None:
            return ListSessionsResponse(sessions=[])

        sessions: list[Session] = []
        async for raw_key in scanner(match=f"{AGENT_SESSION_PREFIX}{app_name}:"):
            raw = await self.redis.get(_as_text(raw_key))
            if raw is None:
                continue
            try:
                stored = _StoredAgentSession.model_validate_json(raw)
            except ValidationError:
                continue
            if user_id is not None and stored.user_id != user_id:
                continue
            sessions.append(
                Session(
                    id=stored.id,
                    app_name=stored.app_name,
                    user_id=stored.user_id,
                    state=stored.state,
                    events=[],
                    last_update_time=stored.last_update_time,
                )
            )
        sessions.sort(key=lambda session: session.last_update_time)
        return ListSessionsResponse(sessions=sessions)

    async def delete_session(
        self, *, app_name: str, user_id: str, session_id: str
    ) -> None:
        """Delete one persisted session."""
        await self.redis.delete(_key(app_name, user_id, session_id))

    async def append_event(self, session: Session, event: Event) -> Event:
        """Apply ADK's in-memory event, then persist identifiers and state only."""
        event = await super().append_event(session, event)
        session.last_update_time = time.time()
        await self._persist(session)
        return event

    async def _persist(self, session: Session) -> None:
        stored = _StoredAgentSession(
            id=session.id,
            app_name=session.app_name,
            user_id=session.user_id,
            state=_state_only(session.state),
            last_update_time=session.last_update_time,
        )
        await self.redis.set(
            _key(session.app_name, session.user_id, session.id),
            stored.model_dump_json(),
            ex=self.ttl_seconds,
        )


def _key(app_name: str, user_id: str, session_id: str) -> str:
    """Name one session with identifiers only."""
    return (
        f"{AGENT_SESSION_PREFIX}{json.dumps(app_name)[1:-1]}:"
        f"{json.dumps(user_id)[1:-1]}:{json.dumps(session_id)[1:-1]}"
    )


def _state_only(state: dict[str, Any]) -> dict[str, Any]:
    """Keep only declared session fields and deep-copy them for storage."""
    return {
        key: json.loads(json.dumps(value, default=str))
        for key, value in state.items()
        if key in _ALLOWED_STATE_KEYS
    }


def _as_text(value: object) -> str:
    return value.decode() if isinstance(value, bytes) else str(value)
