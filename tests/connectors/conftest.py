"""Acceptance configuration for the C-006 connector boundary (FEAT-006, NFR-035).

The suite runs against the connector the way it ships: PostgreSQL provisioned
from the service's own Alembic revision, Redis, the real VaultClient over HTTP
against a local stub vault, and FastAPI's test client driving the mounted C-006
routes. Only the provider edge is a local stub, bound as the adapter transport,
so no test reaches a live provider (tests/AGENTS.md).

Run it with the data services up and the acceptance flag set:

    UMBRA_CONNECTOR_ACCEPTANCE=1 uv run pytest tests/connectors

The connector ships a top-level app package, as the API gateway does. A
whole-workspace run has already imported the gateway's package by the time this
directory is collected, so these modules are collected only when the connector
package can be imported as app. The scoped command above is the run that
executes them.
"""

from __future__ import annotations

import os
import sys
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
CONNECTORS_ROOT = REPO_ROOT / "services" / "connectors"
HERE = Path(__file__).resolve().parent

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

_loaded_app = sys.modules.get("app")
_foreign_app = _loaded_app is not None and not str(
    getattr(_loaded_app, "__path__", [""])[0]
).startswith(str(CONNECTORS_ROOT))

if _foreign_app:
    # Another area owns the name in this process. Skip this directory rather
    # than import the wrong package; the scoped run is the supported entry.
    collect_ignore_glob = ["test_*.py"]
else:
    if str(CONNECTORS_ROOT) not in sys.path:
        sys.path.insert(0, str(CONNECTORS_ROOT))

    from connector_harness import (
        CALLBACK_URL,
        GOOGLE_JWKS_URL,
        GOOGLE_REDIRECT_URI,
        GOOGLE_WEBHOOK_AUDIENCE,
        MICROSOFT_CLIENT_STATE,
        MICROSOFT_REDIRECT_URI,
        OAUTH_STATE_SECRET,
        POSTGRES_BASE,
        REDIS_BASE,
        VAULT_TOKEN,
        ProviderStub,
        StubVault,
        VaultServer,
        bind_database,
        connection_row,
        create_database,
        database_url,
        delete_owner_rows,
        drop_database,
        flush_redis,
        owner_rows,
        postgres_reachable,
        redis_reachable,
        redis_url,
        run_migrations,
        unique_database_name,
    )

    # app.main builds a module-level application on import, so every required
    # setting is present before the package is imported. The fixture replaces
    # these with the run's own database and vault server.
    _IMPORT_DATABASE = unique_database_name()
    os.environ.update(
        {
            "CONNECTOR_ENVIRONMENT": "test",
            "CONNECTOR_BUILD_VERSION": "acceptance",
            "CONNECTOR_DATABASE_URL": database_url(_IMPORT_DATABASE),
            "CONNECTOR_REDIS_URL": redis_url(),
            "CONNECTOR_VAULT_URL": "http://127.0.0.1:9",
            "CONNECTOR_VAULT_TOKEN": VAULT_TOKEN,
            "CONNECTOR_OAUTH_STATE_SECRET": OAUTH_STATE_SECRET,
            "CONNECTOR_GOOGLE_CLIENT_ID": "acceptance-google-client",
            "CONNECTOR_GOOGLE_CLIENT_SECRET": "acceptance-google-secret",
            "CONNECTOR_GOOGLE_REDIRECT_URI": GOOGLE_REDIRECT_URI,
            "CONNECTOR_GOOGLE_WEBHOOK_AUDIENCE": GOOGLE_WEBHOOK_AUDIENCE,
            "CONNECTOR_GOOGLE_JWKS_URL": GOOGLE_JWKS_URL,
            "CONNECTOR_MICROSOFT_CLIENT_ID": "acceptance-microsoft-client",
            "CONNECTOR_MICROSOFT_CLIENT_SECRET": "acceptance-microsoft-secret",
            "CONNECTOR_MICROSOFT_REDIRECT_URI": MICROSOFT_REDIRECT_URI,
            "CONNECTOR_MICROSOFT_WEBHOOK_CLIENT_STATE": MICROSOFT_CLIENT_STATE,
            "CONNECTOR_STRIPE_SECRET_KEY": "sk_test_acceptance",
            "CONNECTOR_STRIPE_WEBHOOK_SECRET": "whsec_acceptance",
            "CONNECTOR_STRIPE_REDIRECT_URI": (
                "https://connector.internal/oauth/stripe/callback"
            ),
            "CONNECTOR_ALLOWED_RETURN_URLS": (
                "http://localhost:3000,umbra://connections"
            ),
        }
    )

    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app
    from app.oauth.flow import OAuthFlow
    from app.oauth.state import OAuthStateStore
    from app.providers.registry import ProviderRegistry
    from app.revocation import RevocationService
    from app.webhooks.lifecycle import LifecycleWebhooks

    ACCEPTANCE_FLAG = "UMBRA_CONNECTOR_ACCEPTANCE"

    def pytest_configure(config: pytest.Config) -> None:
        config.addinivalue_line(
            "markers",
            "connector_acceptance: C-006 acceptance against PostgreSQL, Redis, and "
            "a stubbed provider edge",
        )

    @dataclass
    class AcceptanceStack:
        """The booted connector and the doubles at its provider and vault edges."""

        client: TestClient
        settings: Settings
        database_name: str
        vault_server: VaultServer
        vault: StubVault
        providers: ProviderStub

        @property
        def database_url(self) -> str:
            return database_url(self.database_name)

        def connection_row(self, connection_id: str) -> dict[str, Any] | None:
            return connection_row(connection_id)

        def owner_rows(self, owner_id: str) -> list[dict[str, Any]]:
            return owner_rows(owner_id)

        def connect(
            self,
            owner_id: str,
            provider: str = "google",
            *,
            callback_url: str = CALLBACK_URL,
            code: str = "acceptance-authorization-code",
        ) -> dict[str, Any]:
            """Connect one grant through the product's start and callback routes."""
            started = self.client.post(
                "/internal/v1/connections/authorizations",
                json={
                    "ownerUserId": owner_id,
                    "provider": provider,
                    "callbackUrl": callback_url,
                },
            )
            assert started.status_code == 201, started.text
            state = state_value(started.json()["authorizationUrl"])
            completed = self.client.post(
                "/internal/v1/connections/oauth/callbacks",
                json={"state": state, "code": code},
            )
            assert completed.status_code == 200, completed.text
            body = completed.json()
            assert body["outcome"] == "connected", body
            return body["connection"]

    @dataclass
    class OwnerIds:
        """Owner identifiers created by one scenario, removed in teardown."""

        values: list[str]

        def new(self) -> str:
            owner_id = f"acceptance-owner-{os.urandom(6).hex()}"
            self.values.append(owner_id)
            return owner_id

    def state_value(authorization_url: str) -> str:
        from urllib.parse import parse_qs, urlsplit

        return parse_qs(urlsplit(authorization_url).query)["state"][0]

    def _skip_message() -> str:
        return (
            "the connector acceptance suite needs the Compose data services "
            "(docker compose up -d) and UMBRA_CONNECTOR_ACCEPTANCE=1"
        )

    @pytest.fixture(scope="session")
    def connector_stack() -> Any:
        """Boot the connector against a fresh database, Redis, and stub edges."""
        if os.environ.get(ACCEPTANCE_FLAG) != "1":
            pytest.skip(_skip_message())
        if not postgres_reachable():
            pytest.fail(
                f"PostgreSQL is not reachable at {POSTGRES_BASE}; start it with "
                "'docker compose up -d'"
            )
        if not redis_reachable():
            pytest.fail(
                f"Redis is not reachable at {REDIS_BASE}; start it with "
                "'docker compose up -d'"
            )

        database_name = unique_database_name()
        vault = StubVault()
        vault_server = VaultServer(vault)
        providers = ProviderStub()
        exit_stack = ExitStack()
        created = False
        try:
            create_database(database_name)
            created = True
            bind_database(database_name)
            run_migrations(database_url(database_name))
            vault_server.start()

            settings = Settings(
                _env_file=None,
                environment="test",
                build_version="acceptance",
                database_url=database_url(database_name),
                redis_url=redis_url(),
                vault_url=vault_server.url,
                vault_token=VAULT_TOKEN,
                oauth_state_secret=OAUTH_STATE_SECRET,
                google_client_id="acceptance-google-client",
                google_client_secret="acceptance-google-secret",
                google_redirect_uri=GOOGLE_REDIRECT_URI,
                google_webhook_audience=GOOGLE_WEBHOOK_AUDIENCE,
                google_jwks_url=GOOGLE_JWKS_URL,
                microsoft_client_id="acceptance-microsoft-client",
                microsoft_client_secret="acceptance-microsoft-secret",
                microsoft_redirect_uri=MICROSOFT_REDIRECT_URI,
                microsoft_webhook_client_state=MICROSOFT_CLIENT_STATE,
                stripe_secret_key="sk_test_acceptance",
                stripe_webhook_secret="whsec_acceptance",
                stripe_redirect_uri=(
                    "https://connector.internal/oauth/stripe/callback"
                ),
                allowed_return_urls="http://localhost:3000,umbra://connections",
            )

            application = create_app(settings)
            client = exit_stack.enter_context(TestClient(application))

            # The process lifespan builds the real dependencies. Replace only
            # the provider edge with the recording stub, and rebuild the
            # services that hold the registry so every route uses it; the
            # mounted routes remain the ones the process serves.
            registry = ProviderRegistry(settings, transport=providers.transport)
            state_store = OAuthStateStore(
                application.state.redis,
                secret=OAUTH_STATE_SECRET,
                ttl_seconds=settings.oauth_state_ttl_seconds,
            )
            flow = OAuthFlow(
                settings=settings,
                registry=registry,
                state_store=state_store,
                vault=application.state.vault,
                connections=application.state.connections,
            )
            revocation = RevocationService(
                connections=application.state.connections,
                vault=application.state.vault,
                redis=application.state.redis,
                deletion_queue=settings.vault_deletion_queue,
            )
            webhooks = LifecycleWebhooks(
                registry=registry,
                redis=application.state.redis,
                revocation=revocation,
                replay_ttl_seconds=settings.webhook_replay_ttl_seconds,
            )
            application.state.registry = registry
            application.state.oauth_flow = flow
            application.state.revocation = revocation
            application.state.lifecycle_webhooks = webhooks
            application.state.action_executor = None

            health = client.get("/health")
            assert health.status_code == 200, health.text
            assert health.json()["status"] == "ok", health.text

            flush_redis()
            stack = AcceptanceStack(
                client=client,
                settings=settings,
                database_name=database_name,
                vault_server=vault_server,
                vault=vault,
                providers=providers,
            )
            yield stack
        finally:
            exit_stack.close()
            vault_server.stop()
            if created:
                drop_database(database_name)
            flush_redis()

    @pytest.fixture(scope="session", autouse=True)
    def no_live_provider_egress() -> Any:
        """Fail the run on any outbound socket that is not loopback.

        The provider edge is stubbed at the adapter transport, so a call that
        reaches this guard means some path built its own client. Catching the
        connection here proves the suite reaches no live provider
        (tests/AGENTS.md) instead of relying on the stub being wired in.
        """
        import socket

        original_connect = socket.socket.connect

        def guarded_connect(self: socket.socket, address: Any) -> Any:
            if self.family in (socket.AF_INET, socket.AF_INET6):
                host = address[0]
                if host not in ("127.0.0.1", "::1"):
                    raise AssertionError(
                        "the connector acceptance suite attempted live egress to "
                        f"{host}:{address[1]}; every provider call must use the stub edge"
                    )
            return original_connect(self, address)

        socket.socket.connect = guarded_connect  # type: ignore[method-assign]
        try:
            yield
        finally:
            socket.socket.connect = original_connect  # type: ignore[method-assign]

    @pytest.fixture
    def stack(connector_stack: AcceptanceStack) -> AcceptanceStack:
        return connector_stack

    @pytest.fixture
    def owners() -> OwnerIds:
        return OwnerIds(values=[])

    @pytest.fixture(autouse=True)
    def isolated_acceptance_state(
        connector_stack: AcceptanceStack, owners: OwnerIds
    ) -> Any:
        """Start each scenario from a clean provider edge, vault, and Redis."""
        connector_stack.providers.reset()
        connector_stack.vault.reset()
        flush_redis()
        yield
        for owner_id in owners.values:
            delete_owner_rows(owner_id)
        flush_redis()
