"""Test configuration and doubles for the connector service.

Environment values are set before ``app.main`` is imported so settings
validation succeeds without a real deployment. No test opens a socket: the
database, Redis, vault, and provider HTTP are replaced by doubles.
"""

from __future__ import annotations

import hmac
import json
import os
import sys
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, ClassVar
from urllib.parse import parse_qs, urlparse

_CONNECTORS_ROOT = Path(__file__).resolve().parents[1]
if str(_CONNECTORS_ROOT) not in sys.path:
    sys.path.insert(0, str(_CONNECTORS_ROOT))

os.environ.setdefault(
    "CONNECTOR_DATABASE_URL",
    "postgresql+asyncpg://umbra:umbra-dev@localhost:5432/umbra",
)
os.environ.setdefault("CONNECTOR_REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("CONNECTOR_VAULT_URL", "http://localhost:9000")
os.environ.setdefault("CONNECTOR_VAULT_TOKEN", "test-vault-token")
os.environ.setdefault(
    "CONNECTOR_OAUTH_STATE_SECRET", "test-oauth-state-secret-that-is-long-enough"
)
os.environ.setdefault("CONNECTOR_GOOGLE_CLIENT_ID", "google-client")
os.environ.setdefault("CONNECTOR_GOOGLE_CLIENT_SECRET", "google-secret")
os.environ.setdefault(
    "CONNECTOR_GOOGLE_REDIRECT_URI", "https://connector.internal/oauth/google/callback"
)
os.environ.setdefault(
    "CONNECTOR_GOOGLE_WEBHOOK_AUDIENCE",
    "https://connector.internal/internal/v1/provider-webhooks/google",
)
os.environ.setdefault("CONNECTOR_MICROSOFT_CLIENT_ID", "microsoft-client")
os.environ.setdefault("CONNECTOR_MICROSOFT_CLIENT_SECRET", "microsoft-secret")
os.environ.setdefault(
    "CONNECTOR_MICROSOFT_REDIRECT_URI", "https://connector.internal/oauth/microsoft/callback"
)
os.environ.setdefault(
    "CONNECTOR_MICROSOFT_WEBHOOK_CLIENT_STATE", "microsoft-client-state"
)
os.environ.setdefault("CONNECTOR_STRIPE_SECRET_KEY", "sk_test_stripe-secret")
os.environ.setdefault("CONNECTOR_STRIPE_WEBHOOK_SECRET", "whsec_test-stripe-webhook")
os.environ.setdefault(
    "CONNECTOR_STRIPE_REDIRECT_URI", "https://connector.internal/oauth/stripe/callback"
)
os.environ.setdefault(
    "CONNECTOR_ALLOWED_RETURN_URLS",
    "http://localhost:3000,http://localhost:8080,umbra://connections",
)
os.environ.setdefault("CONNECTOR_BUILD_VERSION", "test-build")
os.environ.setdefault("CONNECTOR_ENVIRONMENT", "test")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import ProviderCredentials, Settings  # noqa: E402
from app.db.repository import ConnectionRecord, MemoryConnectionStore  # noqa: E402
from app.main import create_app  # noqa: E402
from app.oauth.flow import OAuthFlow  # noqa: E402
from app.oauth.state import OAuthStateStore  # noqa: E402
from app.providers.base import (  # noqa: E402
    CapabilitySpec,
    ProviderEvent,
    ProviderExecution,
    ProviderUndo,
    TokenBundle,
    utcnow,
)
from app.revocation import RevocationService  # noqa: E402
from app.vault.client import VaultError  # noqa: E402
from app.webhooks.lifecycle import LifecycleWebhooks  # noqa: E402


class FakeRedis:
    """In-memory Redis double with the operations the connector uses."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.expiries: dict[str, float] = {}
        self.lists: dict[str, list[str]] = {}
        self.reachable = True

    def _purge(self, key: str) -> None:
        deadline = self.expiries.get(key)
        if deadline is not None and deadline <= time.monotonic():
            self.values.pop(key, None)
            self.expiries.pop(key, None)

    async def set(
        self,
        name: str,
        value: str,
        *,
        ex: int | None = None,
        nx: bool = False,
    ) -> bool | None:
        self._purge(name)
        if nx and name in self.values:
            return None
        self.values[name] = value
        if ex is not None:
            self.expiries[name] = time.monotonic() + ex
        return True

    async def get(self, name: str) -> str | None:
        self._purge(name)
        return self.values.get(name)

    async def getdel(self, name: str) -> str | None:
        self._purge(name)
        value = self.values.pop(name, None)
        self.expiries.pop(name, None)
        return value

    async def delete(self, *names: str) -> int:
        removed = 0
        for name in names:
            if name in self.values:
                removed += 1
            self.values.pop(name, None)
            self.expiries.pop(name, None)
        return removed

    async def lpush(self, name: str, value: str) -> int:
        self.lists.setdefault(name, []).insert(0, value)
        return len(self.lists[name])

    async def ping(self) -> bool:
        return self.reachable

    async def aclose(self) -> None:
        return None


class FakeDatabase:
    """Database stand-in that answers the health probe without a socket."""

    def __init__(self, reachable: bool = True) -> None:
        self.reachable = reachable

    async def ping(self) -> bool:
        return self.reachable

    async def dispose(self) -> None:
        return None


class FakeVault:
    """Vault double that records stored token bundles and deletions."""

    def __init__(self) -> None:
        self.secrets: dict[str, TokenBundle] = {}
        self.deleted: list[str] = []
        self.reachable = True
        self.fail_delete = False
        self.fail_store = False
        self.on_delete: Any = None
        self._counter = 0

    @property
    def deleted_tokens(self) -> list[str]:
        return list(self.deleted)

    async def store(
        self,
        *,
        owner_user_id: str,
        provider: str,
        token: TokenBundle,
    ) -> str:
        if self.fail_store:
            raise VaultError("vault store failed")
        self._counter += 1
        reference = f"vault-ref-{self._counter}"
        self.secrets[reference] = token
        return reference

    async def load(self, reference: str) -> TokenBundle:
        return self.secrets[reference]

    async def delete(self, reference: str) -> None:
        if self.on_delete is not None:
            self.on_delete(reference)
        if self.fail_delete:
            raise VaultError("vault delete failed")
        self.secrets.pop(reference, None)
        self.deleted.append(reference)

    async def ping(self) -> bool:
        return self.reachable


class StubAdapter:
    """Provider adapter that never opens a socket."""

    provider = "google"
    api_version = "test-v1"
    capabilities: ClassVar[dict[str, CapabilitySpec]] = {
        "messaging": CapabilitySpec(category="messaging", scopes=("mail.send",)),
        "scheduling": CapabilitySpec(category="scheduling", scopes=("calendar.write",)),
    }

    def __init__(
        self,
        *,
        provider: str = "google",
        webhook_token: str = "google-push-token",
        token: TokenBundle | None = None,
    ) -> None:
        self.provider = provider
        self.webhook_token = webhook_token
        self.token = token or TokenBundle(
            access_token="access-token",
            refresh_token="refresh-token",
            expires_at=datetime.now(UTC),
            scopes=("mail.send", "calendar.write"),
        )
        self.last_state: str | None = None
        self.last_code_verifier: str | None = None
        self.revoked_tokens: list[str] = []
        self.exchange_error: Exception | None = None

    def configured(self) -> bool:
        return True

    def authorization_url(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
        scopes: tuple[str, ...],
    ) -> str:
        self.last_state = state
        return (
            "https://provider.example/authorize?state="
            f"{state}&code_challenge={code_challenge}&redirect_uri={redirect_uri}"
            f"&scope={'%20'.join(scopes)}"
        )

    async def begin_authorization(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
        scopes: tuple[str, ...],
    ) -> str:
        return self.authorization_url(
            state=state,
            code_challenge=code_challenge,
            redirect_uri=redirect_uri,
            scopes=scopes,
        )

    async def exchange_code(
        self,
        *,
        code: str,
        code_verifier: str,
        redirect_uri: str,
    ) -> TokenBundle:
        self.last_code_verifier = code_verifier
        if self.exchange_error is not None:
            raise self.exchange_error
        return self.token

    async def refresh(self, *, refresh_token: str) -> TokenBundle:
        return self.token

    async def revoke(self, *, access_token: str, refresh_token: str | None) -> None:
        self.revoked_tokens.append(refresh_token or access_token)

    async def execute(
        self,
        *,
        category: str,
        parameters: dict[str, Any],
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderExecution:
        return ProviderExecution(status="executed", reversible=True)

    async def undo(
        self,
        *,
        category: str,
        external_reference: str,
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderUndo:
        return ProviderUndo(status="undone")

    async def authentication_handoff(
        self,
        *,
        external_reference: str,
        access_token: str,
    ) -> ProviderExecution:
        return ProviderExecution(
            status="authenticating",
            external_reference=external_reference,
            authentication_url="https://provider.example/authenticate",
            authentication_expires_at=utcnow(),
        )

    async def verify_webhook(self, *, raw_body: bytes, signature: str | None) -> bool:
        if signature is None:
            return False
        return hmac.compare_digest(signature, self.webhook_token)

    def parse_webhook(self, *, raw_body: bytes) -> ProviderEvent:
        payload = json.loads(raw_body)
        return ProviderEvent(
            provider=self.provider,
            kind=payload["kind"],
            occurred_at=utcnow(),
            connection_id=payload.get("connectionId"),
            external_reference=payload.get("externalReference"),
            reason=payload.get("reason"),
        )


class StubRegistry:
    """Registry double backed by StubAdapter instances."""

    def __init__(self, adapters: dict[str, StubAdapter]) -> None:
        self._adapters = adapters

    def get(self, provider: str) -> StubAdapter | None:
        return self._adapters.get(provider)

    def require(self, provider: str) -> StubAdapter:
        return self._adapters[provider]

    def providers(self) -> tuple[str, ...]:
        return tuple(self._adapters)


@dataclass
class Harness:
    """The application and the doubles behind it."""

    client: TestClient
    settings: Settings
    redis: FakeRedis
    vault: FakeVault
    database: FakeDatabase
    registry: StubRegistry
    connections: MemoryConnectionStore
    state_store: OAuthStateStore
    flow: OAuthFlow
    revocation: RevocationService
    webhooks: LifecycleWebhooks
    adapters: dict[str, StubAdapter] = field(default_factory=dict)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None)


@pytest.fixture
def redis() -> FakeRedis:
    return FakeRedis()


@pytest.fixture
def vault() -> FakeVault:
    return FakeVault()


@pytest.fixture
def database() -> FakeDatabase:
    return FakeDatabase()


@pytest.fixture
def harness(
    settings: Settings,
    redis: FakeRedis,
    vault: FakeVault,
    database: FakeDatabase,
) -> Iterator[Harness]:
    adapters = {
        "google": StubAdapter(provider="google"),
        "microsoft": StubAdapter(
            provider="microsoft", webhook_token="microsoft-client-state"
        ),
    }
    registry = StubRegistry(adapters)
    connections = MemoryConnectionStore()
    state_store = OAuthStateStore(
        redis,
        secret=settings.oauth_state_secret.get_secret_value(),
        ttl_seconds=settings.oauth_state_ttl_seconds,
    )
    flow = OAuthFlow(
        settings=settings,
        registry=registry,  # type: ignore[arg-type]
        state_store=state_store,
        vault=vault,  # type: ignore[arg-type]
        connections=connections,
    )
    revocation = RevocationService(
        connections=connections,
        vault=vault,  # type: ignore[arg-type]
        redis=redis,
        deletion_queue=settings.vault_deletion_queue,
    )
    webhooks = LifecycleWebhooks(
        registry=registry,  # type: ignore[arg-type]
        redis=redis,
        revocation=revocation,
        replay_ttl_seconds=settings.webhook_replay_ttl_seconds,
    )

    app = create_app(settings)
    app.state.database = database
    app.state.redis = redis
    app.state.vault = vault
    app.state.registry = registry
    app.state.connections = connections
    app.state.oauth_flow = flow
    app.state.lifecycle_webhooks = webhooks
    app.state.revocation = revocation
    client = TestClient(app)
    try:
        yield Harness(
            client=client,
            settings=settings,
            redis=redis,
            vault=vault,
            database=database,
            registry=registry,
            connections=connections,
            state_store=state_store,
            flow=flow,
            revocation=revocation,
            webhooks=webhooks,
            adapters=adapters,
        )
    finally:
        client.close()


def credentials(provider: str = "google") -> ProviderCredentials:
    """Build adapter credentials for a unit test."""
    from pydantic import SecretStr

    return ProviderCredentials(
        client_id=f"{provider}-client",
        client_secret=SecretStr(f"{provider}-secret"),
        redirect_uri=f"https://connector.internal/oauth/{provider}/callback",
    )


def connection_record(
    *,
    identifier: str = "connection-1",
    user_id: str = "owner-1",
    provider: str = "google",
    scopes: str = "mail.send",
    status: str = "active",
    token_ref: str | None = "vault-ref-1",
) -> ConnectionRecord:
    return ConnectionRecord(
        id=identifier,
        user_id=user_id,
        provider=provider,
        scopes=scopes,
        status=status,
        token_ref=token_ref,
        connected_at=datetime.now(UTC),
    )


def webhook_body(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, separators=(",", ":")).encode("utf-8")


def webhook_token(provider: str) -> str:
    return "google-push-token" if provider == "google" else "microsoft-client-state"


def state_from_url(url: str) -> str:
    return parse_qs(urlparse(url).query)["state"][0]
