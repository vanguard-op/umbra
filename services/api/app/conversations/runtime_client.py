"""Typed client for the C-003 Shadow Runtime turn boundary.

The Conversation Service submits one turn and receives one typed result. The
client mirrors the frozen contract: it validates the response into the declared
shape and maps a failure to one of three classes the service turns into the
FEAT-004 fallback. Owner content is never written to a log line.

The boundary is private: the base URL is read from ``SHADOW_RUNTIME_URL`` and the
turn timeout from ``SHADOW_RUNTIME_TIMEOUT_SECONDS``. Production serves it over
mutual TLS; the local process reaches it over the private network.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import httpx
from pydantic import ValidationError

from app.conversations.schemas import TurnRequest, TurnResult


class TurnUnavailable(Exception):
    """The runtime or a dependency it needs could not answer (C-003 503)."""


class TurnRejected(Exception):
    """The runtime refused the turn with a typed C-003 problem."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class TurnMalformed(Exception):
    """The runtime answered with a body that does not match C-003."""


def turn_idempotency_key(thread_id: str, triggering_message_id: str) -> str:
    """Derive the C-003 turn key from the thread and its triggering message."""
    return f"{thread_id}:{triggering_message_id}"


@dataclass(frozen=True)
class RuntimeConnection:
    """Where the private turn boundary lives and how long a turn may take."""

    base_url: str
    timeout_seconds: float

    @classmethod
    def from_environment(cls) -> RuntimeConnection:
        return cls(
            base_url=os.environ.get(
                "SHADOW_RUNTIME_URL", "http://shadow-runtime.internal"
            ).rstrip("/"),
            timeout_seconds=float(os.environ.get("SHADOW_RUNTIME_TIMEOUT_SECONDS", "20")),
        )


class TurnClient:
    """Protocol-shaped client the service talks to; tests replace it wholesale."""

    async def run_turn(self, request: TurnRequest) -> TurnResult:  # pragma: no cover
        raise NotImplementedError


class HttpTurnClient(TurnClient):
    """Submit a turn to the Shadow Runtime over the C-003 internal route."""

    def __init__(self, connection: RuntimeConnection) -> None:
        self._connection = connection

    async def run_turn(self, request: TurnRequest) -> TurnResult:
        url = f"{self._connection.base_url}/internal/v1/turns"
        try:
            async with httpx.AsyncClient(timeout=self._connection.timeout_seconds) as http:
                response = await http.post(
                    url,
                    content=request.model_dump_json(),
                    headers={"Content-Type": "application/json"},
                )
        except httpx.HTTPError as exc:
            raise TurnUnavailable("The shadow runtime is unavailable.") from exc

        if response.status_code != 200:
            raise _rejected(response)
        try:
            return TurnResult.model_validate(response.json())
        except (ValueError, ValidationError) as exc:
            # A malformed body is a runtime contract failure, never a reply.
            raise TurnMalformed("The turn result does not match C-003.") from exc


def _rejected(response: httpx.Response) -> TurnRejected:
    try:
        payload = response.json()
    except ValueError:
        return TurnRejected("malformed_response")
    code = payload.get("code") if isinstance(payload, dict) else None
    return TurnRejected(str(code) if code else "rejected")


__all__ = [
    "HttpTurnClient",
    "RuntimeConnection",
    "TurnClient",
    "TurnMalformed",
    "TurnRejected",
    "TurnUnavailable",
    "turn_idempotency_key",
]
