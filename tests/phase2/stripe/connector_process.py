"""Run the connector service with a local Stripe test-mode transport.

The connector ships its own top-level `app` package, as the API gateway does,
so the acceptance process imports the connector here while the test process
imports the gateway. The connector's own lifespan creates PostgreSQL, Redis,
and the vault client; after startup this wrapper swaps the provider registry's
transport for :class:`StripeTestMode`, so every Stripe call stays in this
process and no test can reach api.stripe.com (tests/AGENTS.md).

A small test-only control surface under `/__test__/stripe` selects the card a
hosted setup session saves, injects provider 5xx responses, and completes or
abandons a challenged PaymentIntent. It is not part of C-006 and is only ever
mounted by this harness.
"""

from __future__ import annotations

import argparse
import os
import socket
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
CONNECTORS_ROOT = REPO_ROOT / "services" / "connectors"
MIGRATIONS_ROOT = CONNECTORS_ROOT / "app" / "db" / "migrations"

if str(CONNECTORS_ROOT) not in sys.path:
    sys.path.insert(0, str(CONNECTORS_ROOT))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import httpx  # noqa: E402
import uvicorn  # noqa: E402
from fastapi import Request  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from stripe_test_mode import StripeTestMode, UnknownTestCard  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.providers.registry import ProviderRegistry  # noqa: E402


def run_migrations(database_url: str) -> None:
    """Apply the connector's own Alembic revision to the acceptance database."""
    from alembic.config import Config

    from alembic import command

    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_ROOT))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")


def _body(payload: Any) -> dict[str, Any]:
    return payload if isinstance(payload, dict) else {}


def add_control_routes(app, simulator: StripeTestMode) -> None:
    """Mount the test-only Stripe control surface on the connector app."""

    @app.get("/__test__/stripe/state")
    async def stripe_state() -> JSONResponse:
        return JSONResponse(simulator.snapshot())

    @app.post("/__test__/stripe/reset")
    async def stripe_reset() -> JSONResponse:
        simulator.reset()
        return JSONResponse({"reset": True})

    @app.post("/__test__/stripe/card")
    async def stripe_card(request: Request) -> JSONResponse:
        payload = _body(await request.json())
        number = str(payload.get("number", ""))
        try:
            simulator.choose_card(number)
        except UnknownTestCard:
            return JSONResponse(
                {"error": "unknown test card", "number": number}, status_code=422
            )
        return JSONResponse({"card": number})

    @app.post("/__test__/stripe/failures")
    async def stripe_failures(request: Request) -> JSONResponse:
        payload = _body(await request.json())
        simulator.fail_next_payment_intents(int(payload.get("count", 0)))
        return JSONResponse({"count": int(payload.get("count", 0))})

    @app.post("/__test__/stripe/payments/{payment_intent_id}/complete")
    async def stripe_complete(payment_intent_id: str) -> JSONResponse:
        try:
            event = simulator.event_for(payment_intent_id, "complete")
        except KeyError:
            return JSONResponse({"error": "unknown payment"}, status_code=404)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=409)
        return JSONResponse({"event": event})

    @app.post("/__test__/stripe/payments/{payment_intent_id}/abandon")
    async def stripe_abandon(payment_intent_id: str) -> JSONResponse:
        try:
            event = simulator.event_for(payment_intent_id, "abandon")
        except KeyError:
            return JSONResponse({"error": "unknown payment"}, status_code=404)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=409)
        return JSONResponse({"event": event})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port-file", required=True)
    args = parser.parse_args()

    database_url = os.environ["CONNECTOR_DATABASE_URL"]
    if os.environ.get("STRIPE_ACCEPTANCE_MIGRATE") == "1":
        run_migrations(database_url)

    simulator = StripeTestMode(
        secret_key=os.environ.get("CONNECTOR_STRIPE_SECRET_KEY", "sk_test_acceptance")
    )
    settings = Settings()
    app = create_app(settings)
    add_control_routes(app, simulator)

    base_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def lifespan(application):
        async with base_lifespan(application):
            # Replace the provider edge with the local test-mode transport. The
            # OAuth flow and the lifecycle webhooks hold the registry they were
            # built with, so they are rebound to the same stubbed registry.
            registry = ProviderRegistry(
                settings, transport=httpx.MockTransport(simulator.handle)
            )
            application.state.registry = registry
            application.state.oauth_flow._registry = registry
            application.state.lifecycle_webhooks._registry = registry
            application.state.action_executor = None
            yield

    app.router.lifespan_context = lifespan

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind(("127.0.0.1", 0))
    server_socket.listen(128)
    port = server_socket.getsockname()[1]
    Path(args.port_file).write_text(str(port), encoding="utf-8")

    config = uvicorn.Config(app, lifespan="on", log_level="warning", access_log=False)
    uvicorn.Server(config).run(sockets=[server_socket])


if __name__ == "__main__":
    main()
