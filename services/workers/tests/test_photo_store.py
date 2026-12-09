"""S3-compatible profile-photo deletion (NFR-031, NFR-038).

The purge signs a DELETE for the exact per-owner key the identity service wrote.
A missing object is success because the purge may be retried after a partial run.
"""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest

from workers.config import Settings
from workers.storage import S3PhotoStore


def _store(handler, **overrides) -> tuple[S3PhotoStore, list[httpx.Request]]:
    requests: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return handler(request)

    values = {
        "endpoint_url": "https://objects.test",
        "region": "us-east-1",
        "bucket": "umbra-test",
        "access_key_id": "access-key",
        "secret_access_key": "secret-key",
        "clock": lambda: datetime(2026, 12, 5, 12, 0, tzinfo=UTC),
        "transport": httpx.MockTransport(record),
    }
    values.update(overrides)
    return S3PhotoStore(**values), requests


async def test_delete_signs_the_per_owner_object_key() -> None:
    store, requests = _store(lambda _request: httpx.Response(204))

    await store.delete("users/user-1/photo/one.jpg")

    assert len(requests) == 1
    request = requests[0]
    assert request.method == "DELETE"
    assert str(request.url) == "https://objects.test/umbra-test/users/user-1/photo/one.jpg"
    assert request.headers["x-amz-date"] == "20261205T120000Z"
    assert request.headers["authorization"].startswith(
        "AWS4-HMAC-SHA256 Credential=access-key/20261205/us-east-1/s3/aws4_request"
    )
    assert "secret-key" not in str(request.url)
    assert "secret-key" not in request.headers["authorization"]


async def test_a_missing_object_is_success_for_an_idempotent_retry() -> None:
    store, _requests = _store(lambda _request: httpx.Response(404))

    await store.delete("users/user-1/photo/one.jpg")


async def test_a_rejected_deletion_is_retryable() -> None:
    store, _requests = _store(lambda _request: httpx.Response(503))

    with pytest.raises(OSError):
        await store.delete("users/user-1/photo/one.jpg")


def test_incomplete_s3_settings_build_no_store() -> None:
    settings = Settings(
        _env_file=None,
        database_url="sqlite+aiosqlite://",
        redis_url="redis://localhost:0/0",
    )

    assert S3PhotoStore.from_settings(settings) is None