"""Session-state shape and key contract checks (C-003, R-010)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from shadow_runtime.models.turns import VersionStamps
from shadow_runtime.sessions.models import STATE_VERSION, SessionState
from shadow_runtime.sessions.store import (
    SESSION_PREFIX,
    TURN_PREFIX,
    SessionStore,
    session_key,
    turn_key,
)


def make_stamps() -> VersionStamps:
    return VersionStamps(
        runtimeVersion="0.0.0",
        adkVersion="2.15.1",
        promptVersion="v1",
        templateVersion="v1",
        toolSchemaVersion="v1",
        modelVersion="gemini-2.5-pro-001",
        policyDecisionId="decision_1",
    )


def test_session_state_holds_only_identifiers_counters_and_stamps():
    state = SessionState.new("thread_1")
    state.record_turn(
        turn_id="turn_1",
        at=datetime(2026, 12, 5, tzinfo=UTC),
        stamps=make_stamps(),
    )

    payload = state.model_dump(mode="json")
    assert set(payload) == {
        "stateVersion",
        "threadId",
        "turnCount",
        "lastTurnId",
        "lastTurnAt",
        "versionStamps",
    }
    assert payload["stateVersion"] == STATE_VERSION
    assert payload["turnCount"] == 1
    assert "body" not in payload
    assert "content" not in payload


def test_session_state_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        SessionState(threadId="thread_1", body="owner text")


def test_unsupported_state_version_is_refused_on_load():
    import asyncio

    class Redis:
        async def get(self, key: str) -> str:
            return '{"stateVersion": 99, "threadId": "thread_1"}'

        async def set(self, key: str, value: str, *, ex: int | None = None) -> object:
            return True

        async def delete(self, key: str) -> object:
            return 1

        async def ping(self) -> bool:
            return True

    store = SessionStore(Redis(), session_ttl_seconds=60, idempotency_ttl_seconds=60)
    from shadow_runtime.sessions.models import SessionStateError

    with pytest.raises(SessionStateError):
        asyncio.run(store.load("thread_1"))


def test_redis_keys_name_one_thread_or_one_turn_without_content():
    session = session_key("thread_1")
    turn = turn_key("thread_1:msg_1")
    assert session == f"{SESSION_PREFIX}thread_1"
    assert turn.startswith(TURN_PREFIX)
    assert "thread_1:msg_1" not in turn
    assert " " not in session
    assert " " not in turn
