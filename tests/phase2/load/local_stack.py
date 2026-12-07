"""Local provider, vault, and connector doubles for the 2x load run.

The Model Gateway needs an OpenAI-compatible provider; the connector needs a
vault and a Google Calendar endpoint. A local run must not reach a live provider
(tests/AGENTS.md), so this module supplies the three doubles:

* :func:`create_provider_app` returns a schema-valid conversation draft for a
  generation call and a benign classification for a classification call.
* :func:`create_vault_app` stores and resolves opaque token references.
* :func:`local_google_transport` answers Google's calendar and OAuth hosts and
  refuses every other non-local host.

The pins mirror the capability names the real services read, so the local
processes need no product-code change to point at the doubles.
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Request

PROVIDER_MODEL = "local-conversation-v1"
CLASSIFIER_MODEL = "local-classifier-v1"
EMBEDDING_MODEL = "local-embed-v1"
COMPLETION_PATH = "/v1/chat/completions"
EMBEDDING_PATH = "/v1/embeddings"
_GOOGLE_CALENDAR_HOST = "www.googleapis.com"
_GOOGLE_OAUTH_HOST = "oauth2.googleapis.com"
_LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost"})


def _conversation_draft() -> str:
    return json.dumps(
        {
            "body": "Thanks for the note. I can help with that. What time works?",
            "intent": "question",
            "confidence": 0.92,
        }
    )


def _classification() -> str:
    return json.dumps({"label": "none", "score": 0.01})


def _completion_body(payload: dict[str, Any], content: str) -> dict[str, Any]:
    prompt_tokens = sum(
        len(str(message.get("content", ""))) // 4
        for message in payload.get("messages", [])
        if isinstance(message, dict)
    )
    completion_tokens = max(1, len(content) // 4)
    return {
        "id": f"local-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": payload.get("model", PROVIDER_MODEL),
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
    }


def create_provider_app() -> FastAPI:
    """Build the OpenAI-compatible provider double."""
    app = FastAPI(title="local load provider double")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post(COMPLETION_PATH)
    async def chat_completions(payload: dict[str, Any], request: Request) -> dict[str, Any]:
        del request
        classification = "response_format" in payload
        return _completion_body(
            payload, _classification() if classification else _conversation_draft()
        )

    @app.post(EMBEDDING_PATH)
    async def embeddings(payload: dict[str, Any]) -> dict[str, Any]:
        inputs = payload.get("input")
        items = inputs if isinstance(inputs, list) else [inputs]
        return {
            "object": "list",
            "model": payload.get("model", EMBEDDING_MODEL),
            "data": [
                {"object": "embedding", "index": index, "embedding": [0.0] * 1536}
                for index in range(len(items))
            ],
            "usage": {"prompt_tokens": 1, "total_tokens": 1},
        }

    return app


def create_vault_app() -> FastAPI:
    """Build the in-memory token-vault double."""
    app = FastAPI(title="local load vault double")
    app.state.secrets = {}

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/v1/secrets", status_code=200)
    async def store(payload: dict[str, Any]) -> dict[str, str]:
        reference = f"local-vault-{uuid.uuid4().hex[:12]}"
        app.state.secrets[reference] = payload.get("token", {})
        return {"reference": reference}

    @app.get("/v1/secrets/{reference}")
    async def load(reference: str) -> dict[str, Any]:
        token = app.state.secrets.get(reference)
        if token is None:
            raise HTTPException(status_code=404, detail="unknown reference")
        return {"token": token}

    @app.delete("/v1/secrets/{reference}")
    async def delete(reference: str) -> dict[str, bool]:
        app.state.secrets.pop(reference, None)
        return {"deleted": True}

    return app


class LocalGoogleTransport(httpx.AsyncBaseTransport):
    """Answer Google hosts locally and refuse every other remote host."""

    def __init__(self) -> None:
        self._local = httpx.AsyncHTTPTransport()

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if host == _GOOGLE_CALENDAR_HOST:
            return httpx.Response(
                200,
                json={
                    "kind": "calendar#event",
                    "id": "local-event-1",
                    "htmlLink": "https://www.googleapis.com/calendar/event/local-event-1",
                    "status": "confirmed",
                },
                request=request,
            )
        if host == _GOOGLE_OAUTH_HOST:
            return httpx.Response(
                200,
                json={
                    "access_token": "local-access-token",
                    "refresh_token": "local-refresh-token",
                    "expires_in": 3600,
                    "token_type": "Bearer",
                    "scope": "https://www.googleapis.com/auth/calendar.events",
                },
                request=request,
            )
        if host not in _LOCAL_HOSTS:
            raise httpx.ConnectError(f"refused live host {host}", request=request)
        return await self._local.handle_async_request(request)

    async def aclose(self) -> None:
        await self._local.aclose()


def local_google_transport() -> httpx.AsyncBaseTransport:
    """Return the connector's local Google transport."""
    return LocalGoogleTransport()


def provider_capability_pins() -> dict[str, dict[str, Any]]:
    """The Model Gateway pins the local stream uses."""
    return {
        "generation": _model_gateway_pin(PROVIDER_MODEL),
        "classification": _model_gateway_pin(CLASSIFIER_MODEL),
        "embedding": _model_gateway_pin(EMBEDDING_MODEL),
    }


def _model_gateway_pin(model_version: str) -> dict[str, Any]:
    return {
        "provider": "local-stub",
        "modelVersion": model_version,
        "inputMicrosPerMillionTokens": 0,
        "outputMicrosPerMillionTokens": 0,
        "requestsPerMinute": 2_000_000,
        "timeoutSeconds": 10.0,
        "maxRetries": 0,
        "retryBackoffSeconds": 0.0,
    }


def shadow_capability_pins() -> dict[str, dict[str, Any]]:
    """The Shadow Runtime generation pins for the local stream."""
    return {
        capability: {
            "provider": "local-stub",
            "model_version": PROVIDER_MODEL,
            "temperature": 0.4,
            "top_p": 0.95,
            "seed": 7,
        }
        for capability in (
            "conversation",
            "memory_extraction",
            "action_planning",
            "tone",
        )
    }


def api_pool_kwargs(url: str, *, pool_size: int = 80, max_overflow: int = 20) -> dict[str, int]:
    """Return the engine pool override for a local PostgreSQL run.

    The gateway's persistence layer exposes no pool setting; the local launcher
    applies these before the app imports so a 2x run does not deadlock on the
    SQLAlchemy default. A non-PostgreSQL URL keeps its defaults.
    """
    if url.startswith("postgresql"):
        return {"pool_size": pool_size, "max_overflow": max_overflow}
    return {}


provider_app = create_provider_app()
vault_app = create_vault_app()

__all__ = [
    "CLASSIFIER_MODEL",
    "EMBEDDING_MODEL",
    "PROVIDER_MODEL",
    "api_pool_kwargs",
    "create_provider_app",
    "create_vault_app",
    "local_google_transport",
    "provider_app",
    "provider_capability_pins",
    "shadow_capability_pins",
    "vault_app",
]
