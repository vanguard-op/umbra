"""Provider adapter protocol shared by Google, Microsoft, and Stripe (C-006).

Only an adapter module knows a vendor request or response shape. The protocol
declares each capability's minimum scopes, the consent URL, code exchange and
refresh, execution and undo, revocation, and webhook verification. Adapters make
one provider call per invocation; bounded retries belong to the executor.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal, Protocol

import httpx

ProviderName = Literal["google", "microsoft", "stripe"]

ExecutionStatus = Literal["executed", "authenticating", "failed"]

WebhookKind = Literal[
    "authorization_granted",
    "grant_revoked",
    "payment_method_expired",
    "payment_succeeded",
    "payment_failed",
    "authentication_completed",
    "authentication_abandoned",
    "authentication_expired",
    "refund_succeeded",
    "refund_failed",
    "dispute_opened",
]


@dataclass(frozen=True)
class CapabilitySpec:
    """One action category the adapter can perform and the scopes it needs."""

    category: str
    scopes: tuple[str, ...]


@dataclass(frozen=True)
class TokenBundle:
    """Token material exchanged with the vault, never returned to a client."""

    access_token: str
    refresh_token: str | None
    expires_at: datetime
    scopes: tuple[str, ...]
    token_type: str = "Bearer"

    def __post_init__(self) -> None:
        if self.expires_at.tzinfo is None:
            object.__setattr__(self, "expires_at", self.expires_at.replace(tzinfo=UTC))


@dataclass(frozen=True)
class ProviderExecution:
    """The typed outcome of one provider call."""

    status: ExecutionStatus
    external_reference: str | None = None
    reversible: bool = False
    failure_code: str | None = None
    failure_reason: str | None = None
    authentication_url: str | None = None
    authentication_expires_at: datetime | None = None


@dataclass(frozen=True)
class ProviderUndo:
    """The typed outcome of one reversal."""

    status: Literal["undone", "failed"]
    undo_reference: str | None = None
    failure_code: str | None = None
    failure_reason: str | None = None


@dataclass(frozen=True)
class ProviderEvent:
    """A provider lifecycle notification normalized for the gateway to route."""

    provider: ProviderName
    kind: WebhookKind
    occurred_at: datetime
    connection_id: str | None = None
    external_reference: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class ProviderCallError(Exception):
    """A typed provider failure; ``retryable`` guides the executor's bounded retry."""

    code: str
    detail: str
    retryable: bool = False
    retry_after: float | None = None

    def __str__(self) -> str:
        return self.detail


@dataclass(frozen=True)
class ProviderRuntime:
    """Transport and timeout values the registry supplies to every adapter."""

    timeout: httpx.Timeout = field(
        default_factory=lambda: httpx.Timeout(10.0, connect=5.0)
    )
    transport: httpx.AsyncBaseTransport | None = None


class ProviderAdapter(Protocol):
    """The capabilities and calls one provider integration exposes."""

    provider: ProviderName
    api_version: str
    capabilities: Mapping[str, CapabilitySpec]

    def configured(self) -> bool: ...

    def authorization_url(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
        scopes: tuple[str, ...],
    ) -> str: ...

    async def begin_authorization(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
        scopes: tuple[str, ...],
    ) -> str:
        """Return the consent URL, creating a hosted session first when needed."""
        ...

    async def exchange_code(
        self,
        *,
        code: str,
        code_verifier: str,
        redirect_uri: str,
    ) -> TokenBundle: ...

    async def refresh(self, *, refresh_token: str) -> TokenBundle: ...

    async def revoke(self, *, access_token: str, refresh_token: str | None) -> None: ...

    async def execute(
        self,
        *,
        category: str,
        parameters: Mapping[str, Any],
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderExecution: ...

    async def undo(
        self,
        *,
        category: str,
        external_reference: str,
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderUndo: ...

    async def authentication_handoff(
        self,
        *,
        external_reference: str,
        access_token: str,
    ) -> ProviderExecution:
        """Return the provider-hosted step for an execution awaiting owner action."""
        ...

    async def verify_webhook(self, *, raw_body: bytes, signature: str | None) -> bool: ...

    def parse_webhook(self, *, raw_body: bytes) -> ProviderEvent: ...


class HttpAdapter:
    """Shared bounded HTTP client for an adapter.

    A subclass supplies the provider endpoints and response translation. The
    client is created per call so a failed provider cannot hold a pooled socket
    while the service still reports ready (services/connectors/AGENTS.md).
    """

    provider: ProviderName
    api_version: str

    def __init__(self, runtime: ProviderRuntime | None = None) -> None:
        self._runtime = runtime or ProviderRuntime()

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=self._runtime.timeout,
            transport=self._runtime.transport,
            follow_redirects=False,
        )

    def authorization_url(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
        scopes: tuple[str, ...],
    ) -> str:
        raise NotImplementedError

    async def begin_authorization(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
        scopes: tuple[str, ...],
    ) -> str:
        """Default consent start for a provider whose URL needs no server call."""
        return self.authorization_url(
            state=state,
            code_challenge=code_challenge,
            redirect_uri=redirect_uri,
            scopes=scopes,
        )

    async def authentication_handoff(
        self,
        *,
        external_reference: str,
        access_token: str,
    ) -> ProviderExecution:
        """A provider without an owner-authentication step has nothing to resume."""
        raise ProviderCallError(
            code="unsupported_action",
            detail="This provider has no authentication step.",
            retryable=False,
        )

    async def _request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        data: Mapping[str, str] | None = None,
        json: Any | None = None,
        accept_statuses: frozenset[int] | None = None,
    ) -> httpx.Response:
        try:
            async with self._client() as client:
                response = await client.request(
                    method,
                    url,
                    headers=dict(headers or {}),
                    data=dict(data or {}) if data is not None else None,
                    json=json,
                )
        except httpx.TimeoutException as exc:
            raise ProviderCallError(
                code="provider_unavailable",
                detail="The provider did not answer in time.",
                retryable=True,
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderCallError(
                code="provider_unavailable",
                detail="The provider could not be reached.",
                retryable=True,
            ) from exc
        if response.status_code >= 300 and response.status_code < 400:
            raise ProviderCallError(
                code="provider_rejected",
                detail="The provider returned an unexpected redirect.",
                retryable=False,
            )
        if accept_statuses is not None and response.status_code in accept_statuses:
            return response
        if response.status_code == 429 or response.status_code >= 500:
            raise ProviderCallError(
                code="provider_unavailable",
                detail="The provider is temporarily unavailable.",
                retryable=True,
                retry_after=_retry_after(response),
            )
        if response.status_code >= 400:
            raise ProviderCallError(
                code="provider_rejected",
                detail="The provider rejected the request.",
                retryable=False,
            )
        return response


def _retry_after(response: httpx.Response) -> float | None:
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    try:
        return max(float(value), 0.0)
    except ValueError:
        return None


def utcnow() -> datetime:
    return datetime.now(UTC)


__all__ = [
    "CapabilitySpec",
    "ExecutionStatus",
    "HttpAdapter",
    "ProviderAdapter",
    "ProviderCallError",
    "ProviderEvent",
    "ProviderExecution",
    "ProviderName",
    "ProviderRuntime",
    "ProviderUndo",
    "TokenBundle",
    "WebhookKind",
    "utcnow",
]
