"""Thread proposals: persistence, detail projection, and the owner's decision.

A turn that proposes a thread stores the proposal and sends nothing; the owner
edits, sends, or cancels it, and the send opens the friend thread only after the
friendship, block, and policy checks (FEAT-004, Screen 8, Flow 12;
C-001 revision 21, C-003 revision 8).
"""

from __future__ import annotations

import logging
from uuid import uuid4

import httpx
from conversation_helpers import (
    NOW,
    create_block,
    create_friendship,
    create_thread,
    create_thread_proposal,
    create_user,
    get_shadow,
    thread_proposal_result,
)
from sqlalchemy import func, select

from app.persistence.models.conversations import (
    Message,
    Thread,
    ThreadProposal,
)
from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
    ShadowConsent,
    ThreadKind,
    ThreadProposalStatus,
)
from app.persistence.models.policy import PolicyRule


async def _owner_shadow(database):
    """Dana with Jonas as an accepted friend and Dana's shadow conversation."""
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    friendship = await create_friendship(
        database, requester_id=dana.id, addressee_id=jonas.id
    )
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )
    return dana, jonas, friendship, thread


async def _count(database, model) -> int:
    async with database.session() as session:
        return int(await session.scalar(select(func.count()).select_from(model)) or 0)


async def _proposal_events(caplog, event_id: str) -> list[logging.LogRecord]:
    return [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == event_id
    ]


# -- A turn proposes; nothing opens ------------------------------------------


async def test_a_turn_proposal_is_persisted_and_creates_no_thread_or_message(
    database, client: httpx.AsyncClient, auth, turn_client, caplog
) -> None:
    dana, jonas, friendship, thread = await _owner_shadow(database)
    caplog.set_level(logging.INFO, logger="app.conversations.analytics")
    turn_client.result = thread_proposal_result(
        friendship_id=friendship.id, recipient_user_id=jonas.id
    )
    headers = await auth(dana.id)

    sent = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "I want dinner with Jonas this week."},
        headers={**headers, "Idempotency-Key": "intent-dinner"},
    )

    assert sent.status_code == 201
    assert await _count(database, Thread) == 1
    async with database.session() as session:
        assert (
            await session.scalar(
                select(func.count())
                .select_from(Message)
                .where(Message.thread_id == thread.id)
            )
            == 1
        )

    detail = await client.get(f"/v1/threads/{thread.id}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()
    assert body["thread"]["kind"] == "owner_shadow"
    cards = body["proposals"]
    assert len(cards) == 1
    card = cards[0]
    assert card["proposal"]["status"] == "proposed"
    assert card["proposal"]["friendshipId"] == friendship.id
    assert card["proposal"]["recipientUserId"] == jonas.id
    assert card["proposal"]["draftBody"] == "Hi Jonas, shall we get dinner this week?"
    assert "threadId" not in card["proposal"]
    assert "decidedAt" not in card["proposal"]
    assert card["recipient"] == {"id": jonas.id, "displayName": "Jonas Weber"}
    assert card["shadowConsent"] == "persistent"
    assert card["policyBlocked"] is False
    assert "thread" not in card
    assert len(await _proposal_events(caplog, "EVT-040")) == 1


async def test_a_friend_thread_detail_has_no_proposals(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, _owner = await _owner_shadow(database)
    await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
    )
    friend_thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )

    detail = await client.get(
        f"/v1/threads/{friend_thread.id}", headers=await auth(dana.id)
    )

    assert detail.status_code == 200
    assert "proposals" not in detail.json()


# -- Edit --------------------------------------------------------------------


async def test_the_draft_is_editable_only_while_proposed(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, thread = await _owner_shadow(database)
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
    )
    headers = await auth(dana.id)

    edited = await client.patch(
        f"/v1/thread-proposals/{proposal.id}",
        json={"draftBody": "Hi Jonas, dinner at the new place on Thursday?"},
        headers=headers,
    )

    assert edited.status_code == 200
    assert edited.json()["draftBody"] == "Hi Jonas, dinner at the new place on Thursday?"
    detail = await client.get(f"/v1/threads/{thread.id}", headers=headers)
    assert (
        detail.json()["proposals"][0]["proposal"]["draftBody"]
        == "Hi Jonas, dinner at the new place on Thursday?"
    )

    too_long = await client.patch(
        f"/v1/thread-proposals/{proposal.id}",
        json={"draftBody": "x" * 4001},
        headers=headers,
    )
    assert too_long.status_code == 422
    blank = await client.patch(
        f"/v1/thread-proposals/{proposal.id}",
        json={"draftBody": "   "},
        headers=headers,
    )
    assert blank.status_code == 422


async def test_a_decided_proposal_refuses_an_edit(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, _thread = await _owner_shadow(database)
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
        status=ThreadProposalStatus.CANCELLED,
        decided_at=NOW,
    )

    response = await client.patch(
        f"/v1/thread-proposals/{proposal.id}",
        json={"draftBody": "A new draft"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 409


# -- Send --------------------------------------------------------------------


async def test_sending_opens_the_thread_and_sends_the_draft(
    database, client: httpx.AsyncClient, auth, safety_jobs, caplog
) -> None:
    dana, jonas, friendship, owner_thread = await _owner_shadow(database)
    shadow = await get_shadow(database, dana.id)
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
        draft_body="Hi Jonas, dinner on Thursday at seven?",
    )
    caplog.set_level(logging.INFO, logger="app.conversations.analytics")
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/thread-proposals/{proposal.id}/send", headers=headers
    )

    assert response.status_code == 200
    result = response.json()
    assert result["proposal"]["status"] == "confirmed"
    assert result["proposal"]["threadId"] == result["thread"]["id"]
    assert result["proposal"]["decidedAt"]
    assert result["thread"]["kind"] == "shadow_shadow"
    assert result["thread"]["status"] == "active"
    assert result["message"]["body"] == "Hi Jonas, dinner on Thursday at seven?"
    assert "AI agent" not in result["message"]["body"]
    assert result["message"]["senderType"] == "shadow"
    assert result["message"]["senderShadowId"] == shadow.id
    assert "AI agent" in result["message"]["disclosureLabel"]
    assert len(safety_jobs.checks) == 1
    assert safety_jobs.checks[0].message_id == result["message"]["id"]

    thread_detail = await client.get(
        f"/v1/threads/{result['thread']['id']}", headers=headers
    )
    assert thread_detail.status_code == 200
    assert {row["userId"] for row in thread_detail.json()["participants"]} == {
        dana.id,
        jonas.id,
    }

    owner_detail = await client.get(f"/v1/threads/{owner_thread.id}", headers=headers)
    card = owner_detail.json()["proposals"][0]
    assert card["proposal"]["status"] == "confirmed"
    assert card["thread"]["id"] == result["thread"]["id"]
    assert card["thread"]["status"] == "active"

    assert len(await _proposal_events(caplog, "EVT-041")) == 1
    assert len(await _proposal_events(caplog, "EVT-043")) == 1


async def test_a_consent_none_send_is_refused_and_nothing_opens(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, _thread = await _owner_shadow(database)
    async with database.session() as session:
        row = await session.get(type(friendship), friendship.id)
        row.shadow_consent = ShadowConsent.NONE
        await session.commit()
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
    )

    response = await client.post(
        f"/v1/thread-proposals/{proposal.id}/send", headers=await auth(dana.id)
    )

    assert response.status_code == 409
    async with database.session() as session:
        stored = await session.get(ThreadProposal, proposal.id)
        assert stored.status is ThreadProposalStatus.PROPOSED
        assert stored.thread_id is None
    assert await _count(database, Thread) == 1


async def test_a_blocked_send_is_refused_and_nothing_opens(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, _thread = await _owner_shadow(database)
    await create_block(database, user_id=jonas.id, blocked_user_id=dana.id)
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
    )

    response = await client.post(
        f"/v1/thread-proposals/{proposal.id}/send", headers=await auth(dana.id)
    )

    assert response.status_code == 409
    assert await _count(database, Thread) == 1


async def test_a_policy_block_is_refused_and_shown_on_the_card(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, owner_thread = await _owner_shadow(database)
    async with database.session() as session:
        session.add(
            PolicyRule(
                id=str(uuid4()),
                user_id=dana.id,
                scope_type=PolicyScopeType.RELATIONSHIP,
                scope_id=friendship.id,
                action_category=ActionCategory.MESSAGING,
                decision=PolicyDecision.BLOCK,
                spend_limit_cents=None,
                quiet_start=None,
                quiet_end=None,
                approval_window_minutes=None,
                created_at=NOW,
                updated_at=NOW,
            )
        )
        await session.commit()
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
    )
    headers = await auth(dana.id)

    detail = await client.get(f"/v1/threads/{owner_thread.id}", headers=headers)
    card = detail.json()["proposals"][0]
    assert card["policyBlocked"] is True
    assert card["policyReason"]

    response = await client.post(
        f"/v1/thread-proposals/{proposal.id}/send", headers=headers
    )

    assert response.status_code == 409
    assert await _count(database, Thread) == 1


async def test_a_second_send_is_refused(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, _thread = await _owner_shadow(database)
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
    )
    headers = await auth(dana.id)

    first = await client.post(
        f"/v1/thread-proposals/{proposal.id}/send", headers=headers
    )
    second = await client.post(
        f"/v1/thread-proposals/{proposal.id}/send", headers=headers
    )

    assert first.status_code == 200
    assert second.status_code == 409


async def test_sending_one_proposal_cancels_the_others_for_the_friend(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, _thread = await _owner_shadow(database)
    first = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
        draft_body="Dinner on Thursday?",
    )
    second = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
        draft_body="Coffee on Friday?",
    )

    response = await client.post(
        f"/v1/thread-proposals/{first.id}/send", headers=await auth(dana.id)
    )

    assert response.status_code == 200
    async with database.session() as session:
        stored = await session.get(ThreadProposal, second.id)
        assert stored.status is ThreadProposalStatus.CANCELLED
        assert stored.decided_at is not None
        assert stored.thread_id is None


# -- Cancel ------------------------------------------------------------------


async def test_cancel_records_the_decision_and_opens_nothing(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana, jonas, friendship, _thread = await _owner_shadow(database)
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
    )
    caplog.set_level(logging.INFO, logger="app.conversations.analytics")
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/thread-proposals/{proposal.id}/cancel", headers=headers
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "cancelled"
    assert body["decidedAt"]
    assert "threadId" not in body
    assert await _count(database, Thread) == 1
    assert await _count(database, Message) == 0
    assert len(await _proposal_events(caplog, "EVT-042")) == 1

    second = await client.post(
        f"/v1/thread-proposals/{proposal.id}/cancel", headers=headers
    )
    assert second.status_code == 409


# -- Owner scoping and the gateway -------------------------------------------


async def test_a_non_owner_sees_nothing(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, _thread = await _owner_shadow(database)
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
    )
    headers = await auth(jonas.id)

    edit = await client.patch(
        f"/v1/thread-proposals/{proposal.id}",
        json={"draftBody": "A draft the recipient should not see"},
        headers=headers,
    )
    send = await client.post(
        f"/v1/thread-proposals/{proposal.id}/send", headers=headers
    )
    cancel = await client.post(
        f"/v1/thread-proposals/{proposal.id}/cancel", headers=headers
    )

    assert edit.status_code == 404
    assert send.status_code == 404
    assert cancel.status_code == 404


async def test_a_spawned_thread_is_owner_scoped(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship, _thread = await _owner_shadow(database)
    outsider = await create_user(database, display_name="Priya Raman")
    proposal = await create_thread_proposal(
        database,
        owner_id=dana.id,
        recipient_id=jonas.id,
        friendship_id=friendship.id,
    )
    spawned = await client.post(
        f"/v1/thread-proposals/{proposal.id}/send", headers=await auth(dana.id)
    )
    thread_id = spawned.json()["thread"]["id"]

    response = await client.get(
        f"/v1/threads/{thread_id}", headers=await auth(outsider.id)
    )

    assert response.status_code == 404


async def test_the_proposal_routes_require_a_session(
    client: httpx.AsyncClient
) -> None:
    assert (
        await client.patch(
            "/v1/thread-proposals/missing", json={"draftBody": "x"}
        )
    ).status_code == 401
    assert (
        await client.post("/v1/thread-proposals/missing/send")
    ).status_code == 401
    assert (
        await client.post("/v1/thread-proposals/missing/cancel")
    ).status_code == 401


# -- Entity and migration parity --------------------------------------------


def test_thread_proposal_entity_matches_its_table() -> None:
    """The generated entity schema and the ORM table expose the same properties."""
    import json
    from pathlib import Path

    from app.persistence import Base

    schema_path = (
        Path(__file__).resolve().parents[4] / ".contracts" / "schemas" / "ThreadProposal.json"
    )
    schema = json.loads(schema_path.read_text())
    declared = {_snake_case(name) for name in schema["properties"]}
    columns = set(Base.metadata.tables["thread_proposals"].c.keys())

    assert declared <= columns
    assert schema["properties"]["status"]["enum"] == [
        "proposed",
        "confirmed",
        "cancelled",
    ]


def _snake_case(name: str) -> str:
    import re

    first = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first).lower()
