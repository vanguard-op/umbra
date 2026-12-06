"""Signed, single-use OAuth state (C-006, NFR-017)."""

from __future__ import annotations

import types

import pytest

import app.oauth.state as state_module
from app.oauth.state import InvalidStateError, OAuthStateStore


async def _issue(store: OAuthStateStore) -> str:
    state, _ = await store.issue(
        owner_user_id="owner-1",
        provider="google",
        callback_url="http://localhost:3000/settings/connections",
        redirect_uri="https://connector.internal/oauth/google/callback",
        code_verifier="verifier",
        scopes=("mail.send",),
    )
    return state


async def test_state_round_trip_binds_owner_provider_and_verifier(redis):
    store = OAuthStateStore(redis, secret="s" * 32, ttl_seconds=600)
    state = await _issue(store)

    record = await store.consume(state)

    assert record.owner_user_id == "owner-1"
    assert record.provider == "google"
    assert record.redirect_uri == "https://connector.internal/oauth/google/callback"
    assert record.code_verifier == "verifier"
    assert record.scopes == ("mail.send",)


async def test_state_is_single_use(redis):
    store = OAuthStateStore(redis, secret="s" * 32, ttl_seconds=600)
    state = await _issue(store)
    await store.consume(state)

    with pytest.raises(InvalidStateError):
        await store.consume(state)


async def test_edited_state_is_rejected(redis):
    store = OAuthStateStore(redis, secret="s" * 32, ttl_seconds=600)
    state = await _issue(store)
    payload, signature = state.split(".", 1)
    tampered = f"{payload[:-1]}A.{signature}"

    with pytest.raises(InvalidStateError):
        await store.consume(tampered)


async def test_state_signed_with_another_key_is_rejected(redis):
    issuer = OAuthStateStore(redis, secret="a" * 32, ttl_seconds=600)
    verifier = OAuthStateStore(redis, secret="b" * 32, ttl_seconds=600)
    state = await _issue(issuer)

    with pytest.raises(InvalidStateError):
        await verifier.consume(state)


async def test_expired_state_is_rejected(redis, monkeypatch):
    clock = types.SimpleNamespace(time=lambda: 1_000_000.0)
    monkeypatch.setattr(state_module, "time", clock)
    store = OAuthStateStore(redis, secret="s" * 32, ttl_seconds=60)
    state = await _issue(store)

    clock.time = lambda: 1_000_061.0  # type: ignore[method-assign]

    with pytest.raises(InvalidStateError):
        await store.consume(state)


async def test_unknown_state_is_rejected(redis):
    store = OAuthStateStore(redis, secret="s" * 32, ttl_seconds=600)
    state = await _issue(store)
    redis.values.clear()

    with pytest.raises(InvalidStateError):
        await store.consume(state)
