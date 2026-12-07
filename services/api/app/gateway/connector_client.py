"""Typed HTTP client for the C-006 connector service (FEAT-006, NFR-040).

The Action Executor, the connection surface, and the provider-webhook relay are
the only callers. The client sends one typed request and returns the connector's
typed outcome; a typed problem becomes :class:`ConnectorProblem`, and a
transport or server failure becomes :class:`ConnectorUnavailable` so the
caller can keep the action in a retryable state. No token, card datum, or
provider body crosses this boundary (C-006).

The base URL and timeout come from `CONNECTOR_SERVICE_URL` and
`CONNECTOR_SERVICE_TIMEOUT_SECONDS`. Production serves the boundary over mutual
TLS on the private service network; this client never retries a provider call
itself, because the connector owns provider retries and idempotency.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx
from pydantic import ValidationError

from app.gateway.connector_contract import (
    AuthenticationHandoffModel,
    AuthenticationRequestModel,
    ConnectionAuthorizationHandoffModel,
    ConnectionAuthorizationRequestModel,
    ExecutionRequestModel,
    ExecutionResultModel,
    GrantListModel,
    ProviderWebhookAckModel,
    ProviderWebhookModel,
    UndoRequestModel,
    UndoResultModel,
)


class ConnectorUnavailable(Exception):
    """The connector could not answer, or answered outside C-006."""


class ConnectorProblem(Exception):
    """The connector refused the call with a typed C-006 problem."""

    def __init__(
        self,
        *,
        status: int,
        code: str,
        detail: str,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(detail)
        self.status = status
        self.code = code
        self.detail = detail
        self.retry_after = retry_after


@dataclass(frozen=True)
class ConnectorConnection:
    """Where the connector boundary lives and how long one call may take."""

    base_url: str
    timeout_seconds: float


class HttpConnectorClient:
    """Call the frozen C-006 connection, execution, undo, and webhook paths."""

    def __init__(
        self,
        connection: ConnectorConnection,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._connection = connection
        self._transport = transport

    async def create_connection_authorization(
        self, request: ConnectionAuthorizationRequestModel
    ) -> ConnectionAuthorizationHandoffModel:
        """Start a provider consent flow and return its signed handoff."""
        payload = await self._post(
            "/internal/v1/connections/authorizations", request, expected=201
        )
        return _validate(ConnectionAuthorizationHandoffModel, payload)

    async def list_connections(self, *, user_id: str) -> GrantListModel:
        """Read every grant the connector holds for one owner."""
        payload = await self._request(
            "GET",
            "/internal/v1/connections",
            params={"userId": user_id},
        )
        return _validate(GrantListModel, payload)

    async def revoke_connection(self, connection_id: str) -> None:
        """Revoke one grant and delete its vault reference (NFR-035)."""
        await self._request(
            "DELETE",
            f"/internal/v1/connections/{connection_id}",
            expected=204,
        )

    async def execute(self, request: ExecutionRequestModel) -> ExecutionResultModel:
        """Perform one approved action at its provider."""
        payload = await self._post("/internal/v1/executions", request)
        return _validate(ExecutionResultModel, payload)

    async def undo(self, action_id: str, request: UndoRequestModel) -> UndoResultModel:
        """Reverse one executed action at its provider."""
        payload = await self._post(
            f"/internal/v1/executions/{action_id}/undo", request
        )
        return _validate(UndoResultModel, payload)

    async def authentication(
        self, action_id: str, request: AuthenticationRequestModel
    ) -> AuthenticationHandoffModel:
        """Return the provider-hosted step for a challenged purchase."""
        payload = await self._post(
            f"/internal/v1/executions/{action_id}/authentication", request
        )
        return _validate(AuthenticationHandoffModel, payload)

    async def receive_provider_webhook(
        self, provider: str, request: ProviderWebhookModel
    ) -> ProviderWebhookAckModel:
        """Relay one provider request for native verification by the connector."""
        payload = await self._post(
            f"/internal/v1/provider-webhooks/{provider}", request
        )
        return _validate(ProviderWebhookAckModel, payload)

    async def _post(
        self, path: str, payload: object, *, expected: int = 200
    ) -> object:
        return await self._request("POST", path, payload=payload, expected=expected)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        payload: object | None = None,
        params: dict[str, str] | None = None,
        expected: int = 200,
    ) -> object:
        body = _body(payload) if payload is not None else None
        try:
            async with httpx.AsyncClient(
                timeout=self._connection.timeout_seconds,
                transport=self._transport,
            ) as http:
                response = await http.request(
                    method,
                    f"{self._connection.base_url.rstrip('/')}{path}",
                    json=body,
                    params=params,
                    headers={
                        "Content-Type": "application/json"
                    } if body is not None else None,
                )
        except httpx.HTTPError as exc:
            raise ConnectorUnavailable("The connector service did not answer.") from exc

        if response.status_code == expected:
            if expected == 204:
                return None
            try:
                return response.json()
            except ValueError as exc:
                raise ConnectorUnavailable(
                    "The connector service returned an unreadable body."
                ) from exc
        if response.status_code >= 500:
            raise ConnectorUnavailable("The connector service is unavailable.")
        raise _problem(response)


def _body(payload: object) -> object:
    dump = getattr(payload, "model_dump", None)
    if dump is None:
        return payload
    return dump(by_alias=True, mode="json", exclude_none=True)


def _validate(model: type, payload: object):
    try:
        return model.model_validate(payload)  # type: ignore[attr-defined]
    except (ValidationError, TypeError) as exc:
        raise ConnectorUnavailable(
            "The connector service returned a body outside C-006."
        ) from exc


def _problem(response: httpx.Response) -> ConnectorProblem:
    code = "provider_unavailable"
    detail = "The connector service refused the request."
    try:
        body = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict):
        if isinstance(body.get("code"), str):
            code = body["code"]
        if isinstance(body.get("detail"), str):
            detail = body["detail"]
    retry_after: int | None = None
    header = response.headers.get("retry-after")
    if header is not None:
        try:
            retry_after = max(int(header), 0)
        except ValueError:
            retry_after = None
    return ConnectorProblem(
        status=response.status_code,
        code=code,
        detail=detail,
        retry_after=retry_after,
    )


__all__ = [
    "ConnectorConnection",
    "ConnectorProblem",
    "ConnectorUnavailable",
    "HttpConnectorClient",
]
