"""Token-vault client boundary (C-006, NFR-016, NFR-035).

This module is the only code that reads or writes token material. No access
token, refresh token, authorization code, or vault plaintext is written to the
primary store, cached in Redis, logged, or placed in an error payload.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from app.providers.base import TokenBundle


class VaultError(Exception):
    """The vault refused or could not complete a token operation."""


class VaultUnavailable(VaultError):
    """The vault could not be reached."""


class VaultClient:
    """HTTP client for the managed token vault."""

    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        timeout: float = 5.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._timeout = timeout
        self._transport = transport

    async def store(
        self,
        *,
        owner_user_id: str,
        provider: str,
        token: TokenBundle,
    ) -> str:
        """Store one token bundle and return its opaque reference."""
        payload = {
            "ownerUserId": owner_user_id,
            "provider": provider,
            "token": _serialize(token),
        }
        response = await self._request("POST", "/v1/secrets", json=payload)
        try:
            reference = response.json()["reference"]
        except (KeyError, ValueError) as exc:
            raise VaultError("The vault did not return a reference.") from exc
        if not isinstance(reference, str) or not reference:
            raise VaultError("The vault returned an empty reference.")
        return reference

    async def load(self, reference: str) -> TokenBundle:
        """Resolve one reference to token material inside the owner's region."""
        response = await self._request("GET", f"/v1/secrets/{reference}")
        try:
            token = response.json()["token"]
        except (KeyError, ValueError) as exc:
            raise VaultError("The vault did not return token material.") from exc
        return _deserialize(token)

    async def delete(self, reference: str) -> None:
        """Delete one reference; a repeated delete is a no-op."""
        await self._request("DELETE", f"/v1/secrets/{reference}")

    async def ping(self) -> bool:
        """Return whether the vault answers its health route."""
        try:
            response = await self._request("GET", "/health")
            return response.status_code < 400
        except VaultError:
            return False

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: Any | None = None,
    ) -> httpx.Response:
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                transport=self._transport,
                follow_redirects=False,
            ) as client:
                response = await client.request(
                    method,
                    f"{self._base_url}{path}",
                    headers={"Authorization": f"Bearer {self._token}"},
                    json=json,
                )
        except httpx.HTTPError as exc:
            raise VaultUnavailable("The token vault could not be reached.") from exc
        if response.status_code >= 400:
            raise VaultError("The token vault rejected the token operation.")
        return response


def _serialize(token: TokenBundle) -> dict[str, Any]:
    return {
        "accessToken": token.access_token,
        "refreshToken": token.refresh_token,
        "expiresAt": token.expires_at.astimezone(UTC).isoformat(),
        "scopes": list(token.scopes),
        "tokenType": token.token_type,
    }


def _deserialize(value: Any) -> TokenBundle:
    if not isinstance(value, dict):
        raise VaultError("The vault returned malformed token material.")
    access_token = value.get("accessToken")
    expires_at = value.get("expiresAt")
    if not isinstance(access_token, str) or not access_token or not isinstance(expires_at, str):
        raise VaultError("The vault returned malformed token material.")
    try:
        parsed_expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise VaultError("The vault returned malformed token material.") from exc
    scopes = value.get("scopes")
    refresh_token = value.get("refreshToken")
    return TokenBundle(
        access_token=access_token,
        refresh_token=refresh_token if isinstance(refresh_token, str) else None,
        expires_at=parsed_expiry if parsed_expiry.tzinfo else parsed_expiry.replace(tzinfo=UTC),
        scopes=tuple(str(scope) for scope in scopes) if isinstance(scopes, list) else (),
        token_type=str(value.get("tokenType") or "Bearer"),
    )


__all__ = ["VaultClient", "VaultError", "VaultUnavailable"]
