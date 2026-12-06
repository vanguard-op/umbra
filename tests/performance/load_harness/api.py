"""The product HTTP boundary the load scenarios drive (C-001).

Only the routes the two NFRs measure are exposed:
``createMessage`` and ``listMessages`` for NFR-001, and ``decideApproval``,
``executeAction``, and ``getAction`` for NFR-003. Every call records its wall
latency for the run's transport diagnostics, but the scenario budgets are
computed from the product's own entity timestamps, never from these.

The client never logs a token, a message body, or an owner address. A failure is
reported by its status class and a short reason, which is all the report keeps.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Protocol

import httpx


@dataclass(frozen=True)
class TimedResponse:
    """One HTTP exchange, with its status and the server's JSON when present."""

    status: int
    payload: Any
    elapsed: float
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and 200 <= self.status < 300


class LoadApi(Protocol):
    """The measured product routes, as the scenarios call them."""

    async def get_health(self) -> TimedResponse: ...

    async def get_connections(self, token: str) -> TimedResponse: ...

    async def send_message(
        self, token: str, thread_id: str, body: str, idempotency_key: str
    ) -> TimedResponse: ...

    async def list_messages(
        self, token: str, thread_id: str, *, limit: int = 10
    ) -> TimedResponse: ...

    async def decide_approval(
        self, token: str, approval_id: str, idempotency_key: str
    ) -> TimedResponse: ...

    async def execute_action(
        self, token: str, action_id: str, idempotency_key: str
    ) -> TimedResponse: ...

    async def get_action(self, token: str, action_id: str) -> TimedResponse: ...

    async def aclose(self) -> None: ...


class HttpLoadApi:
    """An async httpx client over a staging or local gateway."""

    def __init__(
        self,
        base_url: str,
        *,
        timeout_seconds: float = 30.0,
        max_connections: int = 200,
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=httpx.Timeout(timeout_seconds, connect=10.0),
            limits=httpx.Limits(
                max_connections=max_connections,
                max_keepalive_connections=max_connections // 2,
            ),
            headers={"Accept": "application/json"},
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    @staticmethod
    def _auth(token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    async def _request(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        json: Any = None,
        idempotency_key: str | None = None,
        params: dict[str, Any] | None = None,
    ) -> TimedResponse:
        headers = self._auth(token) if token else {}
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        started = httpx_time()
        try:
            response = await self._client.request(
                method, path, headers=headers, json=json, params=params
            )
        except httpx.HTTPError as exc:
            return TimedResponse(
                status=0,
                payload=None,
                elapsed=httpx_time() - started,
                error=type(exc).__name__,
            )
        elapsed = httpx_time() - started
        payload: Any = None
        if response.content:
            try:
                payload = response.json()
            except ValueError:
                payload = None
        return TimedResponse(
            status=response.status_code,
            payload=payload,
            elapsed=elapsed,
        )

    async def get_health(self) -> TimedResponse:
        return await self._request("GET", "/health")

    async def get_connections(self, token: str) -> TimedResponse:
        return await self._request("GET", "/v1/connections", token=token)

    async def send_message(
        self, token: str, thread_id: str, body: str, idempotency_key: str
    ) -> TimedResponse:
        return await self._request(
            "POST",
            f"/v1/threads/{thread_id}/messages",
            token=token,
            json={"body": body},
            idempotency_key=idempotency_key,
        )

    async def list_messages(
        self, token: str, thread_id: str, *, limit: int = 10
    ) -> TimedResponse:
        return await self._request(
            "GET",
            f"/v1/threads/{thread_id}/messages",
            token=token,
            params={"limit": limit},
        )

    async def decide_approval(
        self, token: str, approval_id: str, idempotency_key: str
    ) -> TimedResponse:
        return await self._request(
            "POST",
            f"/v1/approvals/{approval_id}/decision",
            token=token,
            json={"status": "approved"},
            idempotency_key=idempotency_key,
        )

    async def execute_action(
        self, token: str, action_id: str, idempotency_key: str
    ) -> TimedResponse:
        return await self._request(
            "POST",
            f"/v1/actions/{action_id}/execution",
            token=token,
            idempotency_key=idempotency_key,
        )

    async def get_action(self, token: str, action_id: str) -> TimedResponse:
        return await self._request(
            "GET", f"/v1/actions/{action_id}", token=token
        )


def httpx_time() -> float:
    """Monotonic wall clock for transport diagnostics."""
    return time.perf_counter()


__all__ = ["HttpLoadApi", "LoadApi", "TimedResponse"]