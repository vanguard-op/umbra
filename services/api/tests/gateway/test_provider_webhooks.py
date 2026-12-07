"""The inbound provider lifecycle relay (C-006; FEAT-006, NFR-040).

The gateway carries a provider's exact notification to the connector service,
which verifies it natively, and then routes the normalized event: a revoked or
expired grant leaves the local mirror unusable, and a payment or refund outcome
settles the action the executor started. This is a platform endpoint with no
client operation, so it stays out of the generated OpenAPI document.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import event, select

from app.actions.dependencies import get_action_execution_service
from app.actions.execution import ActionExecutionService
from app.actions.models import Action
from app.connections.dependencies import get_connection_service
from app.connections.service import ConnectionService
from app.gateway.connector_client import ConnectorProblem, ConnectorUnavailable
from app.gateway.connector_contract import (
    ProviderEventModel,
    ProviderWebhookAckModel,
    ProviderWebhookModel,
)
from app.gateway.dependencies import get_connector_client, get_database, get_redis
from app.gateway.idempotency import IdempotencyStore
from app.gateway.principal import SessionStore
from app.main import create_app
from app.persistence import Base
from app.persistence.database import Database
from app.persistence.models.connections import Connection
from app.persistence.models.conversations import Thread
from app.persistence.models.enums import (
    ActionClass,
    ActionStatus,
    ConnectionProvider,
    ConnectionStatus,
    DisclosureState,
    RiskLevel,
    ShadowStatus,
    ShadowTone,
    TargetService,
    ThreadKind,
    ThreadStatus,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.persistence.models.identity import Shadow, User
from app.settings import Settings

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)
CALLBACK_URL = "http://localhost:3000/settings/connections"
_REFERENCE = "pi_relay_1"
_CONNECTION_ID = "connection-stripe-relay"


class FakeRelayConnector:
    """The C-006 webhook relay, recording what the gateway sent."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, ProviderWebhookModel]] = []
        self.ack = ProviderWebhookAckModel(accepted=True, duplicate=False)
        self.failure: Exception | None = None

    async def receive_provider_webhook(
        self, provider: str, request: ProviderWebhookModel
    ) -> ProviderWebhookAckModel:
        self.calls.append((provider, request))
        if self.failure is not None:
            raise self.failure
        return self.ack


class _NoConnectorCalls:
    """The executor's own connector port, unused by the settlement path."""

    async def execute(self, request):  # pragma: no cover - never reached
        raise AssertionError("the relay never executes")

    async def undo(self, action_id, request):  # pragma: no cover - never reached
        raise AssertionError("the relay never undoes")

    async def authentication(self, action_id, request):  # pragma: no cover
        raise AssertionError("the relay never authenticates")


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    path = tmp_path / "provider-webhooks.sqlite3"
    database = Database(f"sqlite+aiosqlite:///{path}")

    @event.listens_for(database.engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection: object, _record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with database.engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    try:
        yield database
    finally:
        await database.dispose()


@pytest.fixture
def connector() -> FakeRelayConnector:
    return FakeRelayConnector()


@pytest.fixture
def relay_app(
    database: Database,
    settings: Settings,
    fake_redis,
    connector: FakeRelayConnector,
) -> FastAPI:
    connections = ConnectionService(
        database=database, connector=connector, callback_url=CALLBACK_URL
    )
    actions = ActionExecutionService(
        database=database, connector=_NoConnectorCalls(), connections=connections
    )
    application = create_app(settings)
    application.state.database = database
    application.state.redis = fake_redis
    application.state.settings = settings
    application.state.sessions = SessionStore(
        fake_redis, settings.access_token_ttl_seconds
    )
    application.state.idempotency = IdempotencyStore(
        fake_redis, settings.idempotency_ttl_seconds
    )
    application.dependency_overrides[get_database] = lambda: database
    application.dependency_overrides[get_redis] = lambda: fake_redis
    application.dependency_overrides[get_connector_client] = lambda: connector
    application.dependency_overrides[get_connection_service] = lambda: connections
    application.dependency_overrides[get_action_execution_service] = lambda: actions
    return application


@pytest.fixture
async def client(relay_app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=relay_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http


async def _seed_challenged_action(database: Database) -> str:
    """A purchase waiting on the Stripe-hosted step, with its active grant."""
    owner_id = str(uuid4())
    shadow_id = str(uuid4())
    thread_id = str(uuid4())
    action_id = str(uuid4())
    async with database.session() as session:
        session.add(
            User(
                id=owner_id,
                display_name="Dana Whitfield",
                email=f"{owner_id}@example.test",
                locale=UserLocale.EN_US,
                role=UserRole.USER,
                age_attested_at=NOW,
                status=UserStatus.ACTIVE,
                created_at=NOW,
            )
        )
        await session.flush()
        session.add(
            Shadow(
                id=shadow_id,
                user_id=owner_id,
                name="Dana's shadow",
                tone=ShadowTone.PLAIN,
                status=ShadowStatus.ACTIVE,
                model_version="test-model",
                created_at=NOW,
            )
        )
        await session.flush()
        session.add(
            Thread(
                id=thread_id,
                kind=ThreadKind.SHADOW_SHADOW,
                status=ThreadStatus.ACTIVE,
                disclosure_state=DisclosureState.LABELED,
                created_at=NOW,
                last_message_at=NOW,
            )
        )
        await session.flush()
        session.add(
            Connection(
                id=_CONNECTION_ID,
                user_id=owner_id,
                provider=ConnectionProvider.STRIPE,
                scopes="stripe.charge",
                status=ConnectionStatus.ACTIVE,
                token_ref=None,
                connected_at=NOW,
            )
        )
        session.add(
            Action(
                id=action_id,
                thread_id=thread_id,
                actor_shadow_id=shadow_id,
                owner_user_id=owner_id,
                category=ActionClass.PURCHASE,
                target_service=TargetService.STRIPE,
                description="Pay the deposit for dinner.",
                parameters={
                    "merchant": "The Ivy",
                    "amountCents": 2500,
                    "currency": "USD",
                },
                risk_level=RiskLevel.LOW,
                status=ActionStatus.AUTHENTICATING,
                reversible=False,
                cost_cents=2500,
                external_reference=_REFERENCE,
                created_at=NOW,
            )
        )
        await session.commit()
    return action_id


def _ack(kind: str, *, connection_id: str | None = None, duplicate: bool = False):
    return ProviderWebhookAckModel(
        accepted=True,
        duplicate=duplicate,
        event=ProviderEventModel(
            provider="stripe",
            kind=kind,  # type: ignore[arg-type]
            connectionId=connection_id,
            externalReference=_REFERENCE,
            occurredAt=NOW,
        ),
    )


async def _get(database: Database, model, identifier: str):
    async with database.session() as session:
        return await session.scalar(select(model).where(model.id == identifier))


async def test_a_confirmed_payment_settles_the_action_through_the_relay(
    database: Database, client: httpx.AsyncClient, connector: FakeRelayConnector,
) -> None:
    """Only the provider's verified confirmation moves the action to executed."""
    action_id = await _seed_challenged_action(database)
    connector.ack = _ack("payment_succeeded")

    response = await client.post(
        "/v1/provider-webhooks/stripe", content=b'{"type":"payment_intent.succeeded"}'
    )

    assert response.status_code == 200, response.text
    assert response.json() == {"accepted": True, "duplicate": False}
    stored = await _get(database, Action, action_id)
    assert stored.status is ActionStatus.EXECUTED
    assert stored.executed_at is not None
    assert connector.calls[0][0] == "stripe"
    assert connector.calls[0][1].raw_body == '{"type":"payment_intent.succeeded"}'


async def test_a_revoked_grant_leaves_the_local_mirror_unusable(
    database: Database, client: httpx.AsyncClient, connector: FakeRelayConnector,
) -> None:
    """C-006: a provider-reported revocation offers a reconnect, not a token."""
    await _seed_challenged_action(database)
    connector.ack = _ack("grant_revoked", connection_id=_CONNECTION_ID)

    response = await client.post("/v1/provider-webhooks/stripe", content=b"{}")

    assert response.status_code == 200
    connection = await _get(database, Connection, _CONNECTION_ID)
    assert connection.status is ConnectionStatus.ERROR
    assert connection.token_ref is None
    assert connection.revoked_at is None


async def test_a_duplicate_event_is_acknowledged_and_changes_nothing_twice(
    database: Database, client: httpx.AsyncClient, connector: FakeRelayConnector,
) -> None:
    """A repeated provider notification is a no-op acknowledgement."""
    action_id = await _seed_challenged_action(database)
    connector.ack = _ack("payment_succeeded", duplicate=True)

    response = await client.post("/v1/provider-webhooks/stripe", content=b"{}")

    assert response.status_code == 200
    assert response.json() == {"accepted": True, "duplicate": True}
    assert (await _get(database, Action, action_id)).status is ActionStatus.EXECUTED


async def test_an_invalid_signature_is_refused(
    client: httpx.AsyncClient, connector: FakeRelayConnector,
) -> None:
    """The connector owns native verification; its refusal reaches the provider."""
    connector.failure = ConnectorProblem(
        status=401, code="invalid_signature", detail="The signature does not verify."
    )

    response = await client.post(
        "/v1/provider-webhooks/stripe",
        content=b"{}",
        headers={"Stripe-Signature": "t=1,v1=bad"},
    )

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")


async def test_an_unreachable_connector_asks_the_provider_to_retry(
    client: httpx.AsyncClient, connector: FakeRelayConnector,
) -> None:
    """A 503 keeps the provider's retry path open and changes nothing locally."""
    connector.failure = ConnectorUnavailable("no answer")

    response = await client.post("/v1/provider-webhooks/stripe", content=b"{}")

    assert response.status_code == 503


async def test_an_oversized_notification_is_refused(client: httpx.AsyncClient) -> None:
    """The gateway bounds the body before it reaches the connector."""
    response = await client.post(
        "/v1/provider-webhooks/stripe", content=b"x" * (1_048_576 + 1)
    )

    assert response.status_code == 413


async def test_an_unsupported_provider_is_not_found(client: httpx.AsyncClient) -> None:
    response = await client.post("/v1/provider-webhooks/unknown", content=b"{}")

    assert response.status_code == 404


async def test_the_google_notification_relays_the_oidc_bearer(
    client: httpx.AsyncClient, connector: FakeRelayConnector,
) -> None:
    """Google Pub/Sub authenticates with an OIDC JWT in Authorization (C-006 rev 1)."""
    connector.ack = _ack("payment_succeeded")

    response = await client.post(
        "/v1/provider-webhooks/google",
        content=b"{}",
        headers={"Authorization": "Bearer id-token", "Content-Type": "application/json"},
    )

    assert response.status_code == 200
    _provider, request = connector.calls[0]
    assert request.signature == "Bearer id-token"
    assert request.content_type == "application/json"


async def test_the_relay_is_not_a_client_operation(relay_app: FastAPI) -> None:
    """The provider endpoint stays out of the generated client contract."""
    assert "/v1/provider-webhooks/{provider}" not in relay_app.openapi()["paths"]