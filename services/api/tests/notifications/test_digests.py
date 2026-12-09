"""Digest history, one digest, and failed-build retry (C-001; FEAT-012, Screen 27)."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
from notification_helpers import (
    create_digest,
    create_digest_item,
    create_user,
)

from app.persistence.models.enums import (
    DigestItemCategory,
    DigestState,
    DigestTargetType,
)


def _at(day: int, hour: int = 9) -> datetime:
    return datetime(2026, 12, day, hour, 0, tzinfo=UTC)


async def test_empty_history_is_an_empty_page(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.get("/v1/digests", headers=await auth(dana.id))

    assert response.status_code == 200
    assert response.json() == {"items": [], "nextCursor": None}


async def test_list_returns_newest_first_with_items_and_counts(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)
    older = await create_digest(database, user_id=dana.id, period_end=_at(7))
    newer = await create_digest(database, user_id=dana.id, period_end=_at(8))
    await create_digest_item(
        database,
        digest_id=older.id,
        category=DigestItemCategory.RESOLVED_THREAD,
        target_id="thread-old",
        occurred_at=_at(7, 8),
    )
    await create_digest_item(
        database,
        digest_id=newer.id,
        category=DigestItemCategory.EXECUTED_ACTION,
        target_type=DigestTargetType.ACTION,
        target_id="action-new",
        occurred_at=_at(8, 10),
    )
    await create_digest_item(
        database,
        digest_id=newer.id,
        category=DigestItemCategory.PENDING_APPROVAL,
        target_type=DigestTargetType.ACTION,
        target_id="action-pending",
        occurred_at=_at(8, 7),
    )
    await create_digest_item(
        database,
        digest_id=newer.id,
        category=DigestItemCategory.RESOLVED_THREAD,
        target_id="thread-new",
        occurred_at=_at(8, 9),
    )

    response = await client.get("/v1/digests", headers=await auth(dana.id))

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body["items"]] == [newer.id, older.id]
    assert body["nextCursor"] is None

    newest = body["items"][0]
    assert newest["state"] == "delivered"
    assert newest["deliveredAt"] == _at(8).isoformat().replace("+00:00", "Z")
    # Pending approvals lead, oldest first; resolved threads then executed
    # actions follow, newest first within each category (FEAT-012).
    assert [item["category"] for item in newest["items"]] == [
        "pending_approval",
        "resolved_thread",
        "executed_action",
    ]
    assert newest["counts"] == {
        "resolvedThread": 1,
        "executedAction": 1,
        "pendingApproval": 1,
        "unfinished": 0,
    }
    # Items name only their target; no thread or action text is duplicated.
    assert set(newest["items"][0]) == {
        "id",
        "digestId",
        "category",
        "targetType",
        "targetId",
        "occurredAt",
    }


async def test_cursor_pages_through_the_history(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)
    digests = [
        await create_digest(database, user_id=dana.id, period_end=_at(day))
        for day in (5, 6, 7)
    ]

    first = await client.get(
        "/v1/digests?limit=2", headers=await auth(dana.id)
    )
    assert first.status_code == 200
    first_body = first.json()
    assert [item["id"] for item in first_body["items"]] == [digests[2].id, digests[1].id]
    assert first_body["nextCursor"]

    second = await client.get(
        f"/v1/digests?limit=2&cursor={first_body['nextCursor']}",
        headers=await auth(dana.id),
    )
    assert second.status_code == 200
    second_body = second.json()
    assert [item["id"] for item in second_body["items"]] == [digests[0].id]
    assert second_body["nextCursor"] is None


async def test_invalid_cursor_is_a_bad_request(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.get(
        "/v1/digests?cursor=not-a-digest-cursor", headers=await auth(dana.id)
    )

    assert response.status_code == 400
    assert response.json()["status"] == 400


async def test_one_digest_returns_its_items_and_counts(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)
    digest = await create_digest(
        database, user_id=dana.id, period_end=_at(8), state=DigestState.HELD
    )
    await create_digest_item(
        database,
        digest_id=digest.id,
        category=DigestItemCategory.UNFINISHED,
        target_type=DigestTargetType.ACTION,
        target_id="action-failed",
        occurred_at=_at(8, 9),
    )

    response = await client.get(
        f"/v1/digests/{digest.id}", headers=await auth(dana.id)
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == digest.id
    assert body["state"] == "held"
    assert body["deliveredAt"] is None
    assert body["counts"]["unfinished"] == 1
    assert body["items"][0]["targetId"] == "action-failed"


async def test_digest_and_history_are_owner_scoped(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    digest = await create_digest(database, user_id=dana.id, period_end=_at(8))
    await create_digest_item(
        database,
        digest_id=digest.id,
        category=DigestItemCategory.RESOLVED_THREAD,
        target_id="thread-dana",
        occurred_at=_at(8, 9),
    )

    jonas_list = await client.get("/v1/digests", headers=await auth(jonas.id))
    assert jonas_list.status_code == 200
    assert jonas_list.json() == {"items": [], "nextCursor": None}

    jonas_detail = await client.get(
        f"/v1/digests/{digest.id}", headers=await auth(jonas.id)
    )
    assert jonas_detail.status_code == 404
    assert "thread-dana" not in jonas_detail.text


async def test_retry_accepts_the_latest_failed_digest_and_queues_one_job(
    client: httpx.AsyncClient, auth, database, fake_redis
) -> None:
    dana = await create_user(database)
    digest = await create_digest(
        database,
        user_id=dana.id,
        period_end=_at(8),
        state=DigestState.FAILED,
    )

    response = await client.post("/v1/digests/retry", headers=await auth(dana.id))

    assert response.status_code == 202
    assert response.content in (b"", b"null")
    queued = fake_redis.sorted["worker:queue:digests.rebuild"]
    assert len(queued) == 1
    envelope = json.loads(next(iter(queued)))
    assert envelope["topic"] == "digests.rebuild"
    assert envelope["job_id"] == f"digest-rebuild:{digest.id}"
    payload = envelope["payload"]
    assert payload["digestId"] == digest.id
    assert payload["userId"] == dana.id
    assert payload["periodStart"] == digest.period_start.isoformat()
    assert payload["periodEnd"] == digest.period_end.isoformat()
    assert payload["reason"] == "retry"

    # A repeated retry while the build is still failed reuses the same effect
    # key, so the worker claims it once even if the transport holds two copies.
    repeated = await client.post("/v1/digests/retry", headers=await auth(dana.id))
    assert repeated.status_code == 202
    queued = fake_redis.sorted["worker:queue:digests.rebuild"]
    assert {
        json.loads(envelope)["job_id"] for envelope in queued
    } == {f"digest-rebuild:{digest.id}"}


async def test_retry_is_refused_when_the_latest_digest_did_not_fail(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)
    await create_digest(
        database, user_id=dana.id, period_end=_at(7), state=DigestState.FAILED
    )
    await create_digest(
        database, user_id=dana.id, period_end=_at(8), state=DigestState.DELIVERED
    )

    response = await client.post("/v1/digests/retry", headers=await auth(dana.id))

    assert response.status_code == 409
    body = response.json()
    assert body["status"] == 409
    assert body["detail"] == "The latest digest has not failed."


async def test_retry_is_refused_when_no_digest_exists(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.post("/v1/digests/retry", headers=await auth(dana.id))

    assert response.status_code == 409


async def test_retry_never_reaches_another_owners_failed_digest(
    client: httpx.AsyncClient, auth, database, fake_redis
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    await create_digest(
        database,
        user_id=dana.id,
        period_end=_at(8),
        state=DigestState.FAILED,
    )

    response = await client.post("/v1/digests/retry", headers=await auth(jonas.id))

    assert response.status_code == 409
    assert "worker:queue:digests.rebuild" not in fake_redis.sorted


async def test_retry_reports_an_unavailable_queue(
    client: httpx.AsyncClient, auth, database, fake_redis
) -> None:
    dana = await create_user(database)
    await create_digest(
        database,
        user_id=dana.id,
        period_end=_at(8),
        state=DigestState.FAILED,
    )
    fake_redis.fail_zadd = True

    response = await client.post("/v1/digests/retry", headers=await auth(dana.id))

    assert response.status_code == 503
    assert response.json()["detail"] == "The digest rebuild could not be queued."