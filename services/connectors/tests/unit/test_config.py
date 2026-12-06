"""Typed configuration guards (NFR-017)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import Settings


def _settings(settings: Settings, **updates) -> Settings:
    return settings.model_copy(update=updates)


def test_vault_url_must_be_https_or_a_real_local_host(settings):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, vault_url="http://localhost.evil.com")


def test_local_vault_url_is_allowed(settings):
    configured = Settings(_env_file=None, vault_url="http://localhost:9000")

    assert configured.vault_url == "http://localhost:9000"


def test_oauth_state_secret_must_be_long_enough(settings):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, oauth_state_secret="short")


def test_return_url_allowlist_rejects_a_lookalike_host(settings):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            allowed_return_urls="http://localhost.evil.com",
        )


def test_provider_credentials_are_absent_when_incomplete(settings):
    incomplete = _settings(settings, google_client_secret=None)

    assert incomplete.provider_credentials("google") is None
