"""The EVT-001 to EVT-004 envelope (analytics.md taxonomy)."""

from __future__ import annotations

import logging

from app.identity.events import (
    EVENT_ACCOUNT_CREATED,
    EVENT_PROFILE_COMPLETED,
    LogAnalyticsEmitter,
)


def test_event_carries_the_common_envelope(caplog):
    emitter = LogAnalyticsEmitter(app_version="1.2.3")

    with caplog.at_level(logging.INFO, logger="app.analytics"):
        emitter.emit(
            EVENT_ACCOUNT_CREATED,
            user_id="user-1",
            session_id="session-1",
            locale="en-GB",
            properties={"locale": "en-GB"},
        )

    payload = caplog.records[-1].analytics
    assert payload["eventId"] == "EVT-001"
    assert payload["event"] == "account_created"
    assert payload["userId"] == "user-1"
    assert payload["sessionId"] == "session-1"
    assert payload["platform"] == "api"
    assert payload["appVersion"] == "1.2.3"
    assert payload["locale"] == "en-GB"
    assert payload["occurredAt"]


def test_profile_event_names_the_profile_step(caplog):
    emitter = LogAnalyticsEmitter(app_version="1.2.3")

    with caplog.at_level(logging.INFO, logger="app.analytics"):
        emitter.emit(
            EVENT_PROFILE_COMPLETED,
            user_id="user-1",
            session_id="session-1",
            locale="en-US",
            properties={"locale": "en-US"},
        )

    payload = caplog.records[-1].analytics
    assert payload["event"] == "profile_completed"
    assert "email" not in payload
    assert "displayName" not in payload
