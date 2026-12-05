"""Friend graph acceptance over the booted gateway (FEAT-003; FEAT-010 consent).

The scenarios create two owners through the product routes, issue an invitation,
resolve it as the recipient, accept with a consent scope, and read the same
consent from both sides. They also exercise the single-use rule, revocation, the
consent-withdrawal path that closes an open thread, and the declared quiet-hours
validation.
"""

from __future__ import annotations

import httpx
import pytest
from tests.support import gate

pytestmark = pytest.mark.gate


async def _accepted_pair(gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]):
    dana = await gate.create_owner(
        gate_http, gate_redis, label="dana", display_name="Dana Whitfield"
    )
    sam = await gate.create_owner(
        gate_http, gate_redis, label="sam", display_name="Sam Okafor"
    )
    owned_emails.extend([dana.email, sam.email])

    invite = await gate_http.post("/v1/invites", json={}, headers=dana.headers)
    assert invite.status_code == 201, invite.text
    link = invite.json()
    assert link["token"]
    assert link["invite"]["status"] == "pending"

    resolved = await gate_http.post(
        f"/v1/invites/{link['token']}/resolution",
        json={"shadowConsent": "persistent"},
        headers={**sam.headers, "Idempotency-Key": f"resolve-{link['invite']['id']}"},
    )
    assert resolved.status_code == 200, resolved.text
    friendship = resolved.json()
    assert friendship["status"] == "pending"
    assert friendship["shadowConsent"] == "persistent"

    accepted = await gate_http.post(
        f"/v1/friendships/{friendship['id']}/decision",
        json={"status": "accepted", "shadowConsent": "persistent"},
        headers=sam.headers,
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["status"] == "accepted"
    return dana, sam, accepted.json(), link


async def test_invite_resolves_once_and_acceptance_shows_the_consent_both_sides(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    dana, sam, friendship, link = await _accepted_pair(gate_http, gate_redis, owned_emails)

    context = await gate_http.get(f"/v1/invites/{link['token']}")
    assert context.status_code == 404, context.text

    replay = await gate_http.post(
        f"/v1/invites/{link['token']}/resolution",
        json={"shadowConsent": "persistent"},
        headers={**sam.headers, "Idempotency-Key": f"resolve-replay-{link['invite']['id']}"},
    )
    assert replay.status_code == 409

    dana_view = await gate_http.get("/v1/friendships", headers=dana.headers)
    sam_view = await gate_http.get("/v1/friendships", headers=sam.headers)
    dana_row = next(
        item for item in dana_view.json()["items"] if item["friendship"]["id"] == friendship["id"]
    )
    sam_row = next(
        item for item in sam_view.json()["items"] if item["friendship"]["id"] == friendship["id"]
    )
    assert dana_row["friendship"]["shadowConsent"] == "persistent"
    assert sam_row["friendship"]["shadowConsent"] == "persistent"
    assert dana_row["counterpart"]["displayName"] == "Sam Okafor"
    assert sam_row["counterpart"]["displayName"] == "Dana Whitfield"

    invitations = await gate_http.get("/v1/invites", headers=dana.headers)
    assert invitations.status_code == 200
    assert all(
        "token" not in item and "tokenHash" not in item
        for item in invitations.json()["items"]
    )


async def test_revoking_a_friendship_blocks_new_shadow_threads(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    dana, _sam, friendship, _link = await _accepted_pair(gate_http, gate_redis, owned_emails)

    revoked = await gate_http.delete(
        f"/v1/friendships/{friendship['id']}", headers=dana.headers
    )
    assert revoked.status_code == 204, revoked.text

    thread = await gate_http.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship["id"]},
        headers=dana.headers,
    )
    assert thread.status_code in {403, 404, 409}, thread.text


async def test_withdrawing_consent_closes_the_open_thread(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """FEAT-010: withdrawal stops contact and leaves the thread read-only."""
    dana, sam, friendship, _link = await _accepted_pair(gate_http, gate_redis, owned_emails)

    thread = await gate_http.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship["id"]},
        headers=dana.headers,
    )
    assert thread.status_code == 201, thread.text
    thread_id = thread.json()["thread"]["id"]

    start = gate.event_log_size()
    withdrawn = await gate_http.patch(
        f"/v1/friendships/{friendship['id']}",
        json={"shadowConsent": "none"},
        headers=sam.headers,
    )
    assert withdrawn.status_code == 200, withdrawn.text
    assert withdrawn.json()["shadowConsent"] == "none"

    events = [
        record
        for record in gate.read_api_events(start=start)
        if record.get("userId") == sam.user["id"]
        and record.get("eventId") in {"EVT-008", "EVT-022"}
    ]
    if gate.API_LOG_PATH:
        assert [record["eventId"] for record in events] == ["EVT-022"], events
        assert events[0]["shadowConsent"] == "none"

    detail = await gate_http.get(f"/v1/threads/{thread_id}", headers=dana.headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["thread"]["status"] == "closed"

    blocked_send = await gate_http.post(
        f"/v1/threads/{thread_id}/messages",
        json={"body": "Are you still there?"},
        headers={**dana.headers, "Idempotency-Key": f"after-withdrawal-{thread_id}"},
    )
    assert blocked_send.status_code in {403, 409}, blocked_send.text


async def test_the_quiet_hours_window_is_validated_and_stored(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """FEAT-003/005, Screen 18: overnight wraps, equal means no window, one field is invalid."""
    owner = await gate.create_owner(gate_http, gate_redis, label="quiet")
    owned_emails.append(owner.email)

    overnight = await gate_http.put(
        "/v1/notification-preference",
        json={
            "digestHour": 8,
            "channels": "push",
            "quietStart": "22:00",
            "quietEnd": "07:00",
        },
        headers=owner.headers,
    )
    assert overnight.status_code == 200, overnight.text
    assert overnight.json()["quietStart"] == "22:00"
    assert overnight.json()["quietEnd"] == "07:00"

    equal = await gate_http.put(
        "/v1/notification-preference",
        json={
            "digestHour": 8,
            "channels": "both",
            "quietStart": "07:00",
            "quietEnd": "07:00",
        },
        headers=owner.headers,
    )
    assert equal.status_code == 200, equal.text

    incomplete = await gate_http.put(
        "/v1/notification-preference",
        json={"digestHour": 8, "channels": "email", "quietStart": "22:00"},
        headers=owner.headers,
    )
    assert incomplete.status_code == 422, incomplete.text


async def test_a_blocked_requester_is_not_notified(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """FEAT-003: a blocked person's request is discarded."""
    dana = await gate.create_owner(gate_http, gate_redis, label="blocker", display_name="Dana")
    sam = await gate.create_owner(gate_http, gate_redis, label="blocked", display_name="Sam")
    owned_emails.extend([dana.email, sam.email])

    blocked = await gate_http.post(
        "/v1/blocks", json={"blockedUserId": sam.user["id"]}, headers=dana.headers
    )
    assert blocked.status_code == 201, blocked.text

    request = await gate_http.post(
        "/v1/friendships", json={"addresseeId": dana.user["id"]}, headers=sam.headers
    )
    # The blocked side learns only that contact is unavailable, never that a
    # block exists; the contract permits 404 for the discarded request.
    assert request.status_code in {201, 403, 404}, request.text
    inbox = await gate_http.get("/v1/friendships", headers=dana.headers)
    assert inbox.json()["items"] == []
