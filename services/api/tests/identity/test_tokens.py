"""Attestation, one-time code, and refresh-credential stores (NFR-014, NFR-019)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from app.identity.tokens import AttestationStore, EmailCodeStore, RefreshTokenStore


def test_attestation_tokens_are_single_use(fake_redis):
    store = AttestationStore(fake_redis, 900)

    token, expires_at = asyncio.run(store.issue())

    assert expires_at > datetime.now(UTC)
    assert asyncio.run(store.consume(token)) is True
    assert asyncio.run(store.consume(token)) is False


def test_attestation_tokens_expire(fake_redis):
    now = [datetime(2026, 1, 1, tzinfo=UTC)]
    store = AttestationStore(fake_redis, 60, clock=lambda: now[0])

    token, _ = asyncio.run(store.issue())
    now[0] = now[0] + timedelta(seconds=61)

    assert asyncio.run(store.consume(token)) is False


def test_email_codes_are_hashed_and_single_use(fake_redis):
    store = EmailCodeStore(fake_redis, ttl_seconds=600, max_attempts=5)

    code = asyncio.run(store.issue("dana@example.com", "sign_in"))
    raw = fake_redis.values["auth:email-code:dana@example.com"]
    assert code not in raw

    assert asyncio.run(store.consume("dana@example.com", code)) == "sign_in"
    assert asyncio.run(store.consume("dana@example.com", code)) is None


def test_email_codes_lock_after_the_attempt_limit(fake_redis):
    store = EmailCodeStore(fake_redis, ttl_seconds=600, max_attempts=3)
    code = asyncio.run(store.issue("dana@example.com", "registration"))
    wrong = "000000" if code != "000000" else "111111"

    for _ in range(3):
        assert asyncio.run(store.consume("dana@example.com", wrong)) is None

    assert asyncio.run(store.consume("dana@example.com", code)) is None


def test_refresh_tokens_rotate_once(fake_redis):
    store = RefreshTokenStore(fake_redis, 30)

    token, _ = asyncio.run(store.issue(user_id="user-1", session_id="session-1"))
    record = asyncio.run(store.rotate(token))

    assert record is not None
    assert record.user_id == "user-1"
    assert record.session_id == "session-1"
    assert asyncio.run(store.rotate(token)) is None


def test_refresh_token_is_revoked_with_its_session(fake_redis):
    store = RefreshTokenStore(fake_redis, 30)
    token, _ = asyncio.run(store.issue(user_id="user-1", session_id="session-1"))

    asyncio.run(store.revoke_for_session("session-1"))

    assert asyncio.run(store.rotate(token)) is None


def test_every_refresh_token_for_an_account_can_be_revoked(fake_redis):
    store = RefreshTokenStore(fake_redis, 30)
    first, _ = asyncio.run(store.issue(user_id="user-1", session_id="session-1"))
    second, _ = asyncio.run(store.issue(user_id="user-1", session_id="session-2"))
    other, _ = asyncio.run(store.issue(user_id="user-2", session_id="session-3"))

    asyncio.run(store.revoke_all_for_user("user-1"))

    assert asyncio.run(store.rotate(first)) is None
    assert asyncio.run(store.rotate(second)) is None
    assert asyncio.run(store.rotate(other)) is not None


def test_refresh_ttl_matches_the_thirty_day_window(fake_redis):
    store = RefreshTokenStore(fake_redis, 30)

    _token, expires_at = asyncio.run(store.issue(user_id="user-1", session_id="session-1"))

    assert expires_at - datetime.now(UTC) > timedelta(days=29)


@pytest.mark.parametrize("purpose", ["sign_in", "registration"])
def test_code_purpose_is_preserved(fake_redis, purpose):
    store = EmailCodeStore(fake_redis, ttl_seconds=600, max_attempts=5)

    code = asyncio.run(store.issue("dana@example.com", purpose))

    assert asyncio.run(store.consume("dana@example.com", code)) == purpose
