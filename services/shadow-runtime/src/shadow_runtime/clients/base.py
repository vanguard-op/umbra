"""Shared HTTP client behavior and typed failure mapping.

A client raises one of four failures; the turn pipeline maps them to the
fallback its owning feature declares. Response bodies are parsed into typed
models and never logged.
"""

from __future__ import annotations

from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

WireModel = TypeVar("WireModel", bound=BaseModel)


class ClientFailure(Exception):
    """Base class for a typed upstream failure."""


class ServiceUnavailable(ClientFailure):
    """The dependency timed out, could not be reached, or returned a 5xx."""


class UpstreamRejected(ClientFailure):
    """The dependency rejected the call with a typed client error."""

    def __init__(
        self,
        status: int,
        code: str | None = None,
        retry_after: int | None = None,
    ) -> None:
        self.status = status
        self.code = code
        self.retry_after = retry_after
        super().__init__(f"upstream rejected the call with status {status}")


class MalformedUpstream(ClientFailure):
    """The dependency returned a body that does not match the declared model."""


class HttpServiceClient:
    """One base URL and one timeout behind a typed JSON call."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self.base_url = base_url.rstrip("/")
        self.http = http
        self.timeout = timeout

    async def post_model(
        self,
        path: str,
        payload: BaseModel,
        response_model: type[WireModel],
    ) -> WireModel:
        """POST a declared shape and parse the declared response."""
        return await self._request(
            "POST",
            path,
            response_model=response_model,
            json=payload.model_dump(mode="json", exclude_none=True),
        )

    async def get_model(self, path: str, response_model: type[WireModel]) -> WireModel:
        """GET a declared response shape."""
        return await self._request("GET", path, response_model=response_model)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        response_model: type[WireModel],
        json: dict[str, Any] | None = None,
    ) -> WireModel:
        url = f"{self.base_url}{path}"
        try:
            response = await self.http.request(
                method,
                url,
                json=json,
                timeout=self.timeout,
            )
        except httpx.HTTPError as exc:
            raise ServiceUnavailable() from exc

        if response.status_code >= 500:
            raise ServiceUnavailable()
        if response.status_code >= 400:
            raise UpstreamRejected(
                response.status_code,
                _problem_code(response),
                _retry_after(response),
            )
        try:
            return response_model.model_validate(response.json())
        except (ValueError, ValidationError) as exc:
            raise MalformedUpstream() from exc


def _problem_code(response: httpx.Response) -> str | None:
    """Read only the typed code from a problem body, never its detail."""
    try:
        body = response.json()
    except ValueError:
        return None
    code = body.get("code") if isinstance(body, dict) else None
    return code if isinstance(code, str) else None


def _retry_after(response: httpx.Response) -> int | None:
    """Read the Retry-After header when it carries whole seconds."""
    value = response.headers.get("retry-after")
    if value is None or not value.isdigit():
        return None
    return int(value)
