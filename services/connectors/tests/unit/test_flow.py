"""OAuth consent start and callback behavior (C-006, FEAT-006)."""

from __future__ import annotations

import json

import pytest
from conftest import state_from_url

from app.oauth.flow import OAuthFlow, _code_challenge
from app.problems import ProblemError


async def test_start_returns_a_pkce_authorization_url(harness):
    handoff = await harness.flow.start(
        owner_user_id="owner-1",
        provider="google",
        callback_url="http://localhost:3000/settings/connections",
    )
    state = state_from_url(handoff.authorization_url)
    verifier = next(
        value
        for key, value in harness.redis.values.items()
        if "connector:oauth:state" in key
    )
    assert state == harness.adapters["google"].last_state
    verifier_value = str(json.loads(verifier)["codeVerifier"])
    assert _code_challenge(verifier_value) in handoff.authorization_url


async def test_start_refuses_a_callback_outside_the_allowlist(harness):
    with pytest.raises(ProblemError) as error:
        await harness.flow.start(
            owner_user_id="owner-1",
            provider="google",
            callback_url="https://evil.example/steal",
        )

    assert error.value.status == 422
    assert error.value.code == "invalid_parameters"


async def test_start_reports_an_unconfigured_provider(harness):
    settings = harness.settings.model_copy(update={"google_client_id": None})
    flow = OAuthFlow(
        settings=settings,
        registry=harness.registry,  # type: ignore[arg-type]
        state_store=harness.state_store,
        vault=harness.vault,  # type: ignore[arg-type]
        connections=harness.connections,
    )

    with pytest.raises(ProblemError) as error:
        await flow.start(
            owner_user_id="owner-1",
            provider="google",
            callback_url="http://localhost:3000/settings/connections",
        )

    assert error.value.status == 503
    assert error.value.code == "provider_unavailable"


async def test_callback_creates_a_grant_and_stores_tokens_only_in_the_vault(harness):
    handoff = await harness.flow.start(
        owner_user_id="owner-1",
        provider="google",
        callback_url="http://localhost:3000/settings/connections",
    )
    state = state_from_url(handoff.authorization_url)

    outcome = await harness.flow.complete(
        state=state,
        code="authorization-code",
        error=None,
        error_description=None,
    )

    assert outcome.outcome == "connected"
    assert outcome.connection is not None
    record = await harness.connections.get(outcome.connection.id)
    assert record is not None
    assert record.token_ref == "vault-ref-1"
    assert record.scopes == "mail.send calendar.write"
    assert "vault-ref-1" in harness.vault.secrets
    assert "authorization-code" not in (record.token_ref or "")
    assert "outcome=connected" in outcome.redirect_url
    assert f"connectionId={record.id}" in outcome.redirect_url


async def test_callback_records_a_denied_consent_without_a_grant(harness):
    handoff = await harness.flow.start(
        owner_user_id="owner-1",
        provider="google",
        callback_url="http://localhost:3000/settings/connections",
    )
    state = state_from_url(handoff.authorization_url)

    outcome = await harness.flow.complete(
        state=state,
        code=None,
        error="access_denied",
        error_description="The owner denied access.",
    )

    assert outcome.outcome == "denied"
    assert outcome.connection is None
    assert harness.connections.records == {}
    assert "outcome=denied" in outcome.redirect_url


async def test_callback_rejects_a_replayed_state(harness):
    handoff = await harness.flow.start(
        owner_user_id="owner-1",
        provider="google",
        callback_url="http://localhost:3000/settings/connections",
    )
    state = state_from_url(handoff.authorization_url)
    await harness.flow.complete(
        state=state, code="code", error=None, error_description=None
    )

    with pytest.raises(ProblemError) as error:
        await harness.flow.complete(
            state=state, code="code", error=None, error_description=None
        )

    assert error.value.status == 409
    assert error.value.code == "invalid_state"


async def test_callback_reports_a_vault_failure_without_a_grant(harness):
    harness.vault.fail_store = True
    handoff = await harness.flow.start(
        owner_user_id="owner-1",
        provider="google",
        callback_url="http://localhost:3000/settings/connections",
    )
    state = state_from_url(handoff.authorization_url)

    outcome = await harness.flow.complete(
        state=state, code="code", error=None, error_description=None
    )

    assert outcome.outcome == "failed"
    assert outcome.connection is None
    assert harness.connections.records == {}


async def test_callback_uses_the_state_bound_verifier(harness):
    handoff = await harness.flow.start(
        owner_user_id="owner-1",
        provider="google",
        callback_url="http://localhost:3000/settings/connections",
    )
    state = state_from_url(handoff.authorization_url)
    await harness.flow.complete(
        state=state, code="code", error=None, error_description=None
    )

    assert harness.adapters["google"].last_code_verifier is not None
    assert len(harness.adapters["google"].last_code_verifier) >= 43
