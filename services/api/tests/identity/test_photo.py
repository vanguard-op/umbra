"""NFR-038 profile photo upload, replace, and removal (Screen 4)."""

from __future__ import annotations

import asyncio

PNG = b"\x89PNG\r\n\x1a\n" + b"pixels"
JPEG = b"\xff\xd8\xff" + b"pixels"
WEBP = b"RIFF" + (4).to_bytes(4, "little") + b"WEBP" + b"pixels"


def _auth(harness, user) -> dict[str, str]:
    return asyncio.run(harness.headers_for(user))


def _upload(client, headers, data=PNG, name="me.png", content_type="image/png"):
    return client.post(
        "/v1/users/me/photo",
        headers=headers,
        files={"photo": (name, data, content_type)},
    )


def test_upload_stores_under_a_per_owner_key(client, harness):
    user = harness.add_user()

    response = _upload(client, _auth(harness, user))

    assert response.status_code == 201
    reference = response.json()["photoUrl"]
    assert reference.startswith(f"users/{user.id}/photo/")
    assert reference.endswith(".png")
    assert harness.photos.objects[reference] == (PNG, "image/png")
    assert harness.users.rows[user.id].photo_url == reference


def test_jpeg_and_webp_are_accepted(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)

    first = _upload(client, headers, data=JPEG, name="me.jpg", content_type="image/jpeg")
    assert first.status_code == 201
    assert first.json()["photoUrl"].endswith(".jpg")

    replaced = client.put(
        "/v1/users/me/photo",
        headers=headers,
        files={"photo": ("me.webp", WEBP, "image/webp")},
    )
    assert replaced.status_code == 200
    assert replaced.json()["photoUrl"].endswith(".webp")


def test_unsupported_image_keeps_the_entered_profile(client, harness, problem):
    user = harness.add_user()
    headers = _auth(harness, user)
    client.patch(
        "/v1/users/me", headers=headers, json={"displayName": "Dana W.", "locale": "en-GB"}
    )

    response = _upload(client, headers, data=b"GIF89a", name="me.gif", content_type="image/gif")

    problem(response, 422, contains="JPEG")
    me = client.get("/v1/users/me", headers=headers).json()
    assert me["displayName"] == "Dana W."
    assert me["locale"] == "en-GB"
    assert "photoUrl" not in me


def test_a_file_over_five_megabytes_is_rejected(client, harness, problem):
    user = harness.add_user()

    response = _upload(
        client,
        _auth(harness, user),
        data=b"\x89PNG\r\n\x1a\n" + b"x" * (5 * 1024 * 1024),
    )

    problem(response, 422, contains="5 MB")


def test_a_second_upload_requires_replace(client, harness, problem):
    user = harness.add_user()
    headers = _auth(harness, user)
    _upload(client, headers)

    problem(_upload(client, headers), 409)


def test_replace_without_a_photo_is_not_found(client, harness, problem):
    user = harness.add_user()

    response = client.put(
        "/v1/users/me/photo",
        headers=_auth(harness, user),
        files={"photo": ("me.png", PNG, "image/png")},
    )

    problem(response, 404)


def test_replace_removes_the_previous_object(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)
    first = _upload(client, headers).json()["photoUrl"]

    replaced = client.put(
        "/v1/users/me/photo",
        headers=headers,
        files={"photo": ("me.png", PNG, "image/png")},
    ).json()["photoUrl"]

    assert first != replaced
    assert first in harness.photos.deleted
    assert replaced in harness.photos.objects


def test_removal_clears_the_reference_and_is_idempotent(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)
    reference = _upload(client, headers).json()["photoUrl"]

    removed = client.delete("/v1/users/me/photo", headers=headers)
    again = client.delete("/v1/users/me/photo", headers=headers)

    assert removed.status_code == 204
    assert again.status_code == 204
    assert reference in harness.photos.deleted
    assert harness.users.rows[user.id].photo_url is None
    assert "photoUrl" not in client.get("/v1/users/me", headers=headers).json()


def test_store_failure_keeps_the_account_unchanged(client, harness, problem):
    user = harness.add_user()
    headers = _auth(harness, user)
    harness.photos.fail = True

    response = _upload(client, headers)

    problem(response, 500)
    assert harness.users.rows[user.id].photo_url is None
