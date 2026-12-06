"""OAuth consent start and callback (C-006, FEAT-006, Screen 14).

The start route issues a signed single-use state with PKCE and returns the
provider URL. The callback carries no owner session: the state binds the owner,
provider, return URL, and PKCE verifier. The code is exchanged server-side, the
token bundle goes only to the vault, and the connection record stores only the
opaque reference.
"""

from __future__ import annotations

import base64
import hashlib
import logging
import secrets
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from app.config import Settings
from app.db.repository import ConnectionRecord, ConnectionStore, now
from app.oauth.scopes import required_scopes
from app.oauth.state import InvalidStateError, OAuthStateStore
from app.problems import ProblemError
from app.providers.base import ProviderCallError
from app.providers.registry import ProviderRegistry
from app.vault.client import VaultClient, VaultError

logger = logging.getLogger("app.oauth.flow")


@dataclass(frozen=True)
class AuthorizationHandoff:
    """The provider consent URL and its expiry."""

    authorization_url: str
    expires_at: datetime


@dataclass(frozen=True)
class CallbackOutcome:
    """The result of one provider callback, without token material."""

    outcome: str
    redirect_url: str
    connection: ConnectionRecord | None = None
    detail: str | None = None


class OAuthFlow:
    """Start consent and consume the provider callback."""

    def __init__(
        self,
        *,
        settings: Settings,
        registry: ProviderRegistry,
        state_store: OAuthStateStore,
        vault: VaultClient,
        connections: ConnectionStore,
    ) -> None:
        self._settings = settings
        self._registry = registry
        self._state_store = state_store
        self._vault = vault
        self._connections = connections

    async def start(
        self,
        *,
        owner_user_id: str,
        provider: str,
        callback_url: str,
    ) -> AuthorizationHandoff:
        """Issue a signed single-use state and return the provider consent URL."""
        adapter = self._registry.get(provider)
        if adapter is None:
            raise ProblemError(
                status=422,
                code="invalid_parameters",
                detail="The provider is not supported.",
            )
        credentials = self._settings.provider_credentials(provider)
        if credentials is None or not adapter.configured():
            raise ProblemError(
                status=503,
                code="provider_unavailable",
                detail=f"The {provider} connection is not configured.",
            )
        if not _return_url_allowed(callback_url, self._settings.return_url_allowlist):
            raise ProblemError(
                status=422,
                code="invalid_parameters",
                detail="The callback URL is not allowed for this deployment.",
            )

        scopes = required_scopes(adapter)
        if not scopes:
            raise ProblemError(
                status=503,
                code="provider_unavailable",
                detail=f"The {provider} connection declares no capabilities.",
            )
        verifier = secrets.token_urlsafe(64)
        challenge = _code_challenge(verifier)
        state, expires_at = await self._state_store.issue(
            owner_user_id=owner_user_id,
            provider=provider,
            callback_url=callback_url,
            redirect_uri=credentials.redirect_uri,
            code_verifier=verifier,
            scopes=scopes,
        )
        try:
            authorization_url = await _begin_authorization(
                adapter,
                state=state,
                code_challenge=challenge,
                redirect_uri=credentials.redirect_uri,
                scopes=scopes,
            )
        except ProviderCallError as exc:
            # A hosted consent session is created at consent time (Stripe). A
            # provider refusal leaves no grant and no state worth keeping.
            logger.warning(
                "connection authorization start failed",
                extra={"provider": provider},
            )
            raise ProblemError(
                status=503,
                code="provider_unavailable",
                detail="The provider could not start the connection.",
            ) from exc
        logger.info(
            "connection authorization started",
            extra={"provider": provider},
        )
        return AuthorizationHandoff(
            authorization_url=authorization_url,
            expires_at=expires_at,
        )

    async def complete(
        self,
        *,
        state: str,
        code: str | None,
        error: str | None,
        error_description: str | None,
    ) -> CallbackOutcome:
        """Consume the state once and either record a grant or report the outcome."""
        try:
            record = await self._state_store.consume(state)
        except InvalidStateError as exc:
            raise ProblemError(
                status=409,
                code="invalid_state",
                detail="The callback state is unknown, expired, or already used.",
            ) from exc

        if error or not code:
            detail = _safe_detail(error_description) or "Consent was not granted."
            logger.info(
                "connection consent denied",
                extra={"provider": record.provider},
            )
            return CallbackOutcome(
                outcome="denied",
                redirect_url=_return_url(record.callback_url, outcome="denied", detail=detail),
                detail=detail,
            )

        adapter = self._registry.get(record.provider)
        if adapter is None:  # pragma: no cover - the state was issued for a registered adapter
            raise ProblemError(
                status=503,
                code="provider_unavailable",
                detail="The provider is no longer available.",
            )
        try:
            token = await adapter.exchange_code(
                code=code,
                code_verifier=record.code_verifier,
                redirect_uri=record.redirect_uri,
            )
        except ProviderCallError as exc:
            if exc.retryable:
                raise ProblemError(
                    status=503,
                    code="provider_unavailable",
                    detail="The provider is temporarily unavailable.",
                ) from exc
            detail = "The provider did not complete the connection."
            logger.warning(
                "connection code exchange failed",
                extra={"provider": record.provider},
            )
            return CallbackOutcome(
                outcome="failed",
                redirect_url=_return_url(record.callback_url, outcome="failed", detail=detail),
                detail=detail,
            )

        try:
            token_ref = await self._vault.store(
                owner_user_id=record.owner_user_id,
                provider=record.provider,
                token=token,
            )
        except VaultError:
            logger.error(
                "connection token could not be stored",
                extra={"provider": record.provider},
            )
            detail = "The connection could not be saved. Try again."
            return CallbackOutcome(
                outcome="failed",
                redirect_url=_return_url(record.callback_url, outcome="failed", detail=detail),
                detail=detail,
            )

        scopes = " ".join(token.scopes) if token.scopes else " ".join(record.scopes)
        try:
            connection = await self._connections.add(
                user_id=record.owner_user_id,
                provider=record.provider,
                scopes=scopes,
                token_ref=token_ref,
                connected_at=now(),
            )
        except Exception:
            # A grant row that cannot be written must not leave a live secret.
            try:
                await self._vault.delete(token_ref)
            except VaultError:
                logger.error(
                    "orphan vault secret after a failed grant write",
                    extra={"provider": record.provider},
                )
            raise

        logger.info(
            "connection authorized",
            extra={"provider": record.provider, "connectionId": connection.id},
        )
        return CallbackOutcome(
            outcome="connected",
            connection=connection,
            redirect_url=_return_url(
                record.callback_url,
                outcome="connected",
                connection_id=connection.id,
            ),
        )


async def _begin_authorization(
    adapter,
    *,
    state: str,
    code_challenge: str,
    redirect_uri: str,
    scopes: tuple[str, ...],
) -> str:
    """Start consent, using a hosted session when the adapter provides one.

    Google and Microsoft build the URL from the request. Stripe needs a
    server-side setup session, so its adapter overrides `begin_authorization`.
    An older adapter without the hook still works through `authorization_url`.
    """
    starter = getattr(adapter, "begin_authorization", None)
    if starter is not None:
        return await starter(
            state=state,
            code_challenge=code_challenge,
            redirect_uri=redirect_uri,
            scopes=scopes,
        )
    return adapter.authorization_url(
        state=state,
        code_challenge=code_challenge,
        redirect_uri=redirect_uri,
        scopes=scopes,
    )


def _code_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def _return_url(
    callback_url: str,
    *,
    outcome: str,
    connection_id: str | None = None,
    detail: str | None = None,
) -> str:
    parts = urlsplit(callback_url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["outcome"] = outcome
    if connection_id:
        query["connectionId"] = connection_id
    if detail:
        query["detail"] = _safe_detail(detail) or "The connection could not be completed."
    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), parts.fragment)
    )


def _return_url_allowed(callback_url: str, allowlist: tuple[str, ...]) -> bool:
    candidate = urlsplit(callback_url)
    if candidate.scheme not in {"https", "http", "umbra"}:
        return False
    for allowed in allowlist:
        base = urlsplit(allowed)
        if candidate.scheme != base.scheme or candidate.netloc != base.netloc:
            continue
        base_path = base.path.rstrip("/")
        # An allow-list entry names an origin; any path on that origin is the
        # same trusted client. An entry with a path restricts it to that subtree.
        if base_path and not (
            candidate.path == base_path or candidate.path.startswith(f"{base_path}/")
        ):
            continue
        return True
    return False


def _safe_detail(value: str | None) -> str | None:
    if not value:
        return None
    return value.strip()[:300]


__all__ = ["AuthorizationHandoff", "CallbackOutcome", "OAuthFlow"]
