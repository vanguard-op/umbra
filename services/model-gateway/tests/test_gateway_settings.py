"""Configuration validation and secret handling."""

from __future__ import annotations

import json
from typing import Any

import pytest
from conftest import make_pin
from model_gateway.config import CapabilityPin, Settings, get_settings
from pydantic import SecretStr, ValidationError


def _pin_document(**overrides: Any) -> dict[str, Any]:
    document: dict[str, Any] = {
        "provider": "stub",
        "modelVersion": "pin-v1",
        "inputMicrosPerMillionTokens": 1_000_000,
        "outputMicrosPerMillionTokens": 2_000_000,
        "requestsPerMinute": 60,
        "timeoutSeconds": 1.0,
        "maxRetries": 1,
        "retryBackoffSeconds": 0.0,
    }
    document.update(overrides)
    return document


def test_defaults_have_no_provider_secret_or_invented_pin(monkeypatch: Any) -> None:
    monkeypatch.delenv("MODEL_GATEWAY_PROVIDER_API_KEY", raising=False)
    monkeypatch.delenv("MODEL_GATEWAY_CAPABILITY_PINS", raising=False)

    settings = Settings(_env_file=None)

    assert settings.provider_api_key is None
    assert settings.provider_name is None
    assert settings.capability_pins == {}


def test_a_secret_never_appears_in_a_repr() -> None:
    settings = Settings(_env_file=None, provider_api_key=SecretStr("super-secret-value"))

    assert settings.provider_api_key is not None
    assert "super-secret-value" not in repr(settings)
    assert "super-secret-value" not in str(settings.provider_api_key)


def test_capability_pins_load_from_the_environment_as_json(monkeypatch: Any) -> None:
    monkeypatch.setenv(
        "MODEL_GATEWAY_CAPABILITY_PINS",
        json.dumps(
            {
                "generation": _pin_document(),
                "embedding": _pin_document(modelVersion="embed-v1"),
            }
        ),
    )
    get_settings.cache_clear()

    settings = Settings(_env_file=None)

    assert settings.capability_pins["generation"].model_version == "pin-v1"
    assert settings.capability_pins["embedding"].model_version == "embed-v1"
    get_settings.cache_clear()


def test_a_negative_price_is_rejected() -> None:
    with pytest.raises(ValidationError):
        CapabilityPin(
            provider="stub",
            model_version="pin-v1",
            input_micros_per_million_tokens=-1,
            output_micros_per_million_tokens=0,
            requests_per_minute=60,
            timeout_seconds=1.0,
            max_retries=0,
            retry_backoff_seconds=0.0,
        )


def test_a_zero_rate_limit_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make_pin(requests_per_minute=0)


def test_provider_credentials_load_as_a_secret(monkeypatch: Any) -> None:
    monkeypatch.setenv("MODEL_GATEWAY_PROVIDER_API_KEY", "env-secret")

    settings = Settings(_env_file=None)

    assert settings.provider_api_key is not None
    assert settings.provider_api_key.get_secret_value() == "env-secret"
    assert "env-secret" not in repr(settings)
