"""Signature Version 4 signing and the S3 profile-photo store (NFR-038)."""

from __future__ import annotations

import asyncio
import hashlib
from datetime import UTC, datetime

import httpx
import pytest

from app.identity.config import IdentitySettings
from app.identity.storage import PhotoStoreError, S3PhotoStore

SECRET = "wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY"
FIXED_CLOCK = lambda: datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)  # noqa: E731


def _store(**overrides) -> S3PhotoStore:
    values = {
        "endpoint_url": "http://localhost:9000",
        "region": "us-east-1",
        "bucket": "umbra-dev",
        "access_key_id": "AKIDEXAMPLE",
        "secret_access_key": SECRET,
        "clock": FIXED_CLOCK,
    }
    values.update(overrides)
    return S3PhotoStore(**values)


def test_signing_key_matches_the_signature_chain():
    store = _store()

    assert store._signing_key("20150830").hex() == (
        "32f78051dcde24c552811d654f4a769112bb834b03975cdd6b1fd7d16248c269"
    )


def test_put_signs_a_path_style_request():
    store = _store()
    url, headers = store._signature_headers(
        "PUT", "users/dana/photo/one.png", b"pixels", "image/png"
    )

    assert url == "http://localhost:9000/umbra-dev/users/dana/photo/one.png"
    assert headers["host"] == "localhost:9000"
    assert headers["x-amz-content-sha256"] == hashlib.sha256(b"pixels").hexdigest()
    assert headers["x-amz-date"] == "20260101T120000Z"
    assert headers["content-type"] == "image/png"
    assert headers["authorization"].startswith(
        "AWS4-HMAC-SHA256 Credential=AKIDEXAMPLE/20260101/us-east-1/s3/aws4_request, "
    )
    assert "SignedHeaders=content-type;host;x-amz-content-sha256;x-amz-date" in headers[
        "authorization"
    ]


def test_virtual_host_style_addresses_the_bucket():
    store = _store(force_path_style=False)

    url, host = store._url_and_host("users/dana/photo/one.png")

    assert url == "http://umbra-dev.localhost:9000/users/dana/photo/one.png"
    assert host == "umbra-dev.localhost:9000"


def test_put_sends_the_object_to_the_store():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["url"] = str(request.url)
        seen["body"] = request.content
        seen["authorization"] = request.headers["authorization"]
        return httpx.Response(200)

    store = _store(transport=httpx.MockTransport(handler))

    asyncio.run(store.put("users/dana/photo/one.png", b"pixels", "image/png"))

    assert seen["method"] == "PUT"
    assert str(seen["url"]).endswith("/umbra-dev/users/dana/photo/one.png")
    assert seen["body"] == b"pixels"
    assert str(seen["authorization"]).startswith("AWS4-HMAC-SHA256 ")


def test_delete_works_without_a_body():
    methods: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        methods.append(request.method)
        return httpx.Response(204)

    store = _store(transport=httpx.MockTransport(handler))

    asyncio.run(store.delete("users/dana/photo/one.png"))

    assert methods == ["DELETE"]


def test_get_returns_the_stored_bytes_with_a_signed_request():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["url"] = str(request.url)
        seen["authorization"] = request.headers["authorization"]
        return httpx.Response(200, content=b"pixels", headers={"content-type": "image/png"})

    store = _store(transport=httpx.MockTransport(handler))

    data = asyncio.run(store.get("users/dana/photo/one.png"))

    assert data == b"pixels"
    assert seen["method"] == "GET"
    assert str(seen["url"]).endswith("/umbra-dev/users/dana/photo/one.png")
    assert str(seen["authorization"]).startswith("AWS4-HMAC-SHA256 ")


def test_a_rejected_read_is_reported():
    store = _store(
        transport=httpx.MockTransport(lambda request: httpx.Response(404))
    )

    with pytest.raises(PhotoStoreError):
        asyncio.run(store.get("users/dana/photo/one.png"))


def test_a_rejected_write_is_reported():
    store = _store(
        transport=httpx.MockTransport(lambda request: httpx.Response(403))
    )

    with pytest.raises(PhotoStoreError):
        asyncio.run(store.put("users/dana/photo/one.png", b"pixels", "image/png"))


def test_store_is_configured_from_settings():
    configured = IdentitySettings(
        _env_file=None,
        s3_endpoint_url="http://localhost:9000",
        s3_bucket="umbra-dev",
        s3_access_key_id="key",
        s3_secret_access_key="secret",
    )
    incomplete = IdentitySettings(_env_file=None, s3_endpoint_url="http://localhost:9000")

    assert S3PhotoStore.from_settings(configured) is not None
    assert S3PhotoStore.from_settings(incomplete) is None
