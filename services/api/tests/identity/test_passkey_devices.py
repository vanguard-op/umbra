"""The owner device list and one-credential removal (C-001 revision 4).

FEAT-001 lets the owner see each registered passkey's transports and last-used
time in Settings (Screen 18); NFR-013/NFR-019 keep the WebAuthn credential id,
public key, and signature counter server-side. The list and the remove operation
are owner-scoped: another account's passkey is reported as absent.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from app.identity.passkeys import StoredCredential


def _auth(harness, user) -> dict[str, str]:
    return asyncio.run(harness.headers_for(user))


def _seed(
    harness,
    user,
    *,
    credential_id: str,
    created_at: datetime,
    last_used_at: datetime | None = None,
    transports: tuple[str, ...] = ("internal",),
    key: bytes = b"cose-key",
) -> str:
    asyncio.run(
        harness.passkey_store.save(
            StoredCredential(
                credential_id=credential_id,
                user_id=user.id,
                public_key=key,
                sign_count=2,
                transports=transports,
                created_at=created_at,
                last_used_at=last_used_at or created_at,
            )
        )
    )
    return harness.passkey_store.ids[credential_id]


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def test_device_list_returns_the_owner_projection_without_secrets(client, harness):
    user = harness.add_user()
    created_at = datetime(2026, 1, 1, 9, 0, tzinfo=UTC)
    passkey_id = _seed(
        harness,
        user,
        credential_id="credential-1",
        created_at=created_at,
        transports=("internal", "hybrid"),
    )

    response = client.get("/v1/users/me/passkeys", headers=_auth(harness, user))

    assert response.status_code == 200
    payload = response.json()
    assert payload["nextCursor"] is None
    assert len(payload["items"]) == 1
    item = payload["items"][0]
    assert set(item) == {"id", "transports", "createdAt", "lastUsedAt"}
    assert item["id"] == passkey_id
    assert item["id"] != "credential-1"
    assert item["transports"] == "internal hybrid"
    assert _parse(item["createdAt"]) == created_at
    # A passkey that has never signed in reports its registration time.
    assert _parse(item["lastUsedAt"]) == created_at
    for secret in ("credentialId", "publicKey", "signatureCounter"):
        assert secret not in item


def test_device_list_reports_the_last_used_time_after_sign_in(client, harness):
    user = harness.add_user()
    created_at = datetime(2026, 1, 1, 9, 0, tzinfo=UTC)
    used_at = created_at + timedelta(hours=2)
    _seed(harness, user, credential_id="credential-1", created_at=created_at)
    asyncio.run(
        harness.passkey_store.record_assertion(
            "credential-1", sign_count=3, used_at=used_at
        )
    )

    response = client.get("/v1/users/me/passkeys", headers=_auth(harness, user))

    assert response.status_code == 200
    assert _parse(response.json()["items"][0]["lastUsedAt"]) == used_at


def test_device_list_is_owner_scoped(client, harness):
    owner = harness.add_user(email="owner@example.com")
    other = harness.add_user(email="other@example.com")
    _seed(
        harness,
        other,
        credential_id="other-credential",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    response = client.get("/v1/users/me/passkeys", headers=_auth(harness, owner))

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_device_list_pages_with_an_opaque_cursor(client, harness):
    user = harness.add_user()
    base = datetime(2026, 1, 1, tzinfo=UTC)
    for index in range(3):
        _seed(
            harness,
            user,
            credential_id=f"credential-{index}",
            created_at=base + timedelta(minutes=index),
        )
    headers = _auth(harness, user)

    first = client.get("/v1/users/me/passkeys?limit=2", headers=headers)

    assert first.status_code == 200
    assert len(first.json()["items"]) == 2
    cursor = first.json()["nextCursor"]
    assert cursor

    second = client.get(
        f"/v1/users/me/passkeys?limit=2&cursor={cursor}", headers=headers
    )

    assert second.status_code == 200
    assert len(second.json()["items"]) == 1
    assert second.json()["nextCursor"] is None
    first_ids = {item["id"] for item in first.json()["items"]}
    second_ids = {item["id"] for item in second.json()["items"]}
    assert first_ids.isdisjoint(second_ids)


def test_an_invalid_cursor_is_a_client_error(client, harness, problem):
    user = harness.add_user()

    response = client.get(
        "/v1/users/me/passkeys?cursor=not-a-cursor", headers=_auth(harness, user)
    )

    problem(response, 400, contains="cursor")


def test_remove_revokes_only_the_named_credential(client, harness):
    user = harness.add_user()
    base = datetime(2026, 1, 1, tzinfo=UTC)
    removed_id = _seed(
        harness, user, credential_id="credential-1", created_at=base
    )
    kept_id = _seed(
        harness,
        user,
        credential_id="credential-2",
        created_at=base + timedelta(minutes=1),
    )
    headers = _auth(harness, user)

    response = client.delete(f"/v1/users/me/passkeys/{removed_id}", headers=headers)

    assert response.status_code == 204
    listed = client.get("/v1/users/me/passkeys", headers=headers).json()["items"]
    assert [item["id"] for item in listed] == [kept_id]
    # A removed credential can no longer resolve a sign-in.
    assert asyncio.run(harness.passkey_store.get("credential-1")) is None
    assert asyncio.run(harness.passkey_store.get("credential-2")) is not None


def test_removing_another_owners_passkey_is_not_found(client, harness, problem):
    owner = harness.add_user(email="owner@example.com")
    other = harness.add_user(email="other@example.com")
    other_id = _seed(
        harness,
        other,
        credential_id="other-credential",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    response = client.delete(
        f"/v1/users/me/passkeys/{other_id}", headers=_auth(harness, owner)
    )

    problem(response, 404)
    assert asyncio.run(harness.passkey_store.get("other-credential")) is not None


def test_removing_an_unknown_passkey_is_not_found(client, harness, problem):
    user = harness.add_user()

    response = client.delete(
        "/v1/users/me/passkeys/does-not-exist", headers=_auth(harness, user)
    )

    problem(response, 404)


def test_the_device_list_requires_a_session(client, problem):
    problem(client.get("/v1/users/me/passkeys"), 401)
