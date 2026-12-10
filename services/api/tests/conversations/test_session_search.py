"""C-005 revision 6 session-message search (FEAT-004, Flow 12).

The harness searches the session the owner is in, not another. These tests cover
a match, a missed query, a case-insensitive newest-first result, the limit, the
owner scoping, and the unknown-session failure.
"""

from __future__ import annotations

from datetime import timedelta

import httpx
from conversation_helpers import (
    NOW,
    add_message,
    create_thread,
    create_user,
)

from app.persistence.models.enums import SenderType, ThreadKind


async def _session_with_messages(database, owner_id: str, bodies: list[str]):
    session = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[owner_id],
        last_message_at=NOW,
    )
    for index, body in enumerate(bodies):
        await add_message(
            database,
            thread_id=session.id,
            sender_type=SenderType.HUMAN,
            body=body,
            sender_user_id=owner_id,
            created_at=NOW - timedelta(minutes=len(bodies) - index),
        )
    return session


async def _search(
    client: httpx.AsyncClient, thread_id: str, query: str, limit: int = 20
) -> httpx.Response:
    return await client.post(
        "/internal/v1/session-messages/search",
        json={"threadId": thread_id, "query": query, "limit": limit},
    )


async def test_search_returns_only_the_named_sessions_matching_messages(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    session = await _session_with_messages(
        database, dana.id, ["The museum opens at ten.", "Dinner on Friday?"]
    )
    other_session = await _session_with_messages(
        database, dana.id, ["The museum is closed on Monday."]
    )

    response = await _search(client, session.id, "museum")

    assert response.status_code == 200
    assert [message["body"] for message in response.json()["messages"]] == [
        "The museum opens at ten."
    ]
    assert {message["threadId"] for message in response.json()["messages"]} == {
        session.id
    }
    assert other_session.id != session.id


async def test_search_is_case_insensitive_and_returns_newest_first(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    session = await _session_with_messages(
        database,
        dana.id,
        ["Museum one", "unrelated", "MUSEUM two", "Museum three"],
    )

    response = await _search(client, session.id, "MuSeUm")

    assert response.status_code == 200
    assert [message["body"] for message in response.json()["messages"]] == [
        "Museum three",
        "MUSEUM two",
        "Museum one",
    ]


async def test_search_with_no_match_returns_no_messages(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    session = await _session_with_messages(
        database, dana.id, ["The museum opens at ten."]
    )

    response = await _search(client, session.id, "gallery")

    assert response.status_code == 200
    assert response.json() == {"messages": []}


async def test_search_limit_caps_the_returned_messages(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    session = await _session_with_messages(
        database, dana.id, ["Museum one", "Museum two", "Museum three"]
    )

    response = await _search(client, session.id, "museum", limit=2)

    assert response.status_code == 200
    assert [message["body"] for message in response.json()["messages"]] == [
        "Museum three",
        "Museum two",
    ]


async def test_search_never_reads_another_owners_session(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    dana_session = await _session_with_messages(
        database, dana.id, ["Museum with Dana"]
    )
    jonas_session = await _session_with_messages(
        database, jonas.id, ["Museum with Jonas"]
    )

    dana_response = await _search(client, dana_session.id, "museum")

    assert [
        message["body"] for message in dana_response.json()["messages"]
    ] == ["Museum with Dana"]
    assert jonas_session.id != dana_session.id


async def test_an_unknown_session_is_a_c005_not_found(
    database, client: httpx.AsyncClient
) -> None:
    response = await _search(client, "session_missing", "museum")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    payload = response.json()
    assert payload["status"] == 404
    assert payload["code"] == "not_found"


async def test_a_thread_with_no_owner_is_not_searchable(
    database, client: httpx.AsyncClient
) -> None:
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[],
        last_message_at=NOW,
    )
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SYSTEM,
        body="Museum note",
    )

    response = await _search(client, thread.id, "museum")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


async def test_a_malformed_search_request_is_a_c005_400(
    database, client: httpx.AsyncClient
) -> None:
    response = await client.post(
        "/internal/v1/session-messages/search",
        json={"threadId": "session_1", "query": "", "limit": 20},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"
