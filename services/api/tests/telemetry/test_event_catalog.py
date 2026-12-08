"""The server analytics catalog for the audit's new events (EVT-033..EVT-038).

`analytics.md` fixes each row's name, feature, and key properties. The catalog in
`app/telemetry/events.py` is the single registry: the emitter resolves an event
by id or name through it and rejects a payload whose keys drift from the declared
properties.
"""

from __future__ import annotations

from typing import Any

import pytest

from app.telemetry.events import (
    ANALYTICS_EVENT_IDS,
    ANALYTICS_EVENT_NAMES,
    ANALYTICS_EVENTS,
    AnalyticsEmitter,
)


class RecordingQueue:
    def __init__(self) -> None:
        self.published: list[dict[str, Any]] = []

    async def publish(self, **kwargs: Any) -> None:
        self.published.append(kwargs)


# analytics.md "Event Taxonomy": EVT-033 through EVT-038 with their declared rows.
NEW_EVENTS = [
    ("EVT-033", "data_copy_requested", "FEAT-015", (), {}),
    ("EVT-034", "account_deletion_requested", "FEAT-015", (), {}),
    ("EVT-035", "thread_paused", "FEAT-004", ("cause",), {"cause": "owner"}),
    ("EVT-036", "thread_resumed", "FEAT-004", ("cause",), {"cause": "safety"}),
    ("EVT-037", "friendship_revoked", "FEAT-003", (), {}),
    (
        "EVT-038",
        "voice_updated",
        "FEAT-013",
        ("scope", "tone"),
        {"scope": "friendship", "tone": "warm"},
    ),
]


def _emit(emitter: AnalyticsEmitter, event_id: str, payload: dict[str, Any]) -> None:
    emitter.emit(
        event_id,
        user_id="user-1",
        session_id="session-1",
        locale="en-US",
        properties=payload,
    )


@pytest.mark.parametrize(
    ("event_id", "name", "feature", "properties", "payload"),
    NEW_EVENTS,
    ids=[row[0] for row in NEW_EVENTS],
)
def test_each_new_event_resolves_by_id_and_by_name_with_its_declared_row(
    event_id: str,
    name: str,
    feature: str,
    properties: tuple[str, ...],
    payload: dict[str, Any],
) -> None:
    definition = ANALYTICS_EVENTS[event_id]

    assert definition.name == name
    assert definition.feature == feature
    assert definition.properties == properties
    assert ANALYTICS_EVENT_NAMES[event_id] == name
    assert ANALYTICS_EVENT_IDS[name] == event_id


async def test_each_new_event_publishes_only_its_declared_payload() -> None:
    queue = RecordingQueue()
    emitter = AnalyticsEmitter(queue, app_version="test")

    for event_id, _name, _feature, _properties, payload in NEW_EVENTS:
        await emitter.publish(
            event_id,
            user_id="user-1",
            session_id="session-1",
            locale="en-US",
            properties=payload,
        )

    events = [job["payload"]["event"] for job in queue.published]
    assert [event["name"] for event in events] == [row[1] for row in NEW_EVENTS]
    assert [event["payload"] for event in events] == [row[4] for row in NEW_EVENTS]


def test_a_payload_that_drifts_from_the_declared_properties_is_rejected() -> None:
    emitter = AnalyticsEmitter(RecordingQueue(), app_version="test")

    with pytest.raises(ValueError, match="missing=\\['cause'\\]"):
        _emit(emitter, "EVT-035", {})
    with pytest.raises(ValueError, match="unexpected=\\['cause'\\]"):
        _emit(emitter, "EVT-033", {"cause": "owner"})


def test_an_unknown_event_is_still_rejected() -> None:
    emitter = AnalyticsEmitter(RecordingQueue(), app_version="test")

    assert ANALYTICS_EVENT_NAMES.get("EVT-999") is None
    assert ANALYTICS_EVENT_IDS.get("not_a_product_event") is None
    with pytest.raises(ValueError, match="unknown analytics event"):
        _emit(emitter, "EVT-999", {})