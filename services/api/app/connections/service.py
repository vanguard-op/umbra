"""Connected-account rules (C-001; FEAT-006, Screen 14).

The service owns one transaction per revoke, validates a cursor before touching
the database, and builds the provider consent URL from configured values only.
The provider callback, authorization-code exchange, and vault write happen in
``services/connectors``; this service never mints or stores OAuth state, and
never sees token material.

A provider whose consent configuration is incomplete is reported as
unavailable (503) instead of receiving a fabricated URL.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

from app.connections import repository
from app.connections.config import ConnectionSettings, ProviderAuthorizationConfig
from app.connections.pagination import decode_cursor, encode_cursor
from app.connections.schemas import (
    ConnectionAuthorization,
    ConnectionPage,
    ConnectionView,
)
from app.errors import ProblemException
from app.persistence.database import Database
from app.persistence.models._common import utcnow
from app.persistence.models.enums import (
    ConnectionProvider,
    ConnectionStatus,
    TargetService,
)

# Which connected providers can serve one action's target service. Calendar and
# email are the same grant on both vendors; Stripe is the purchase rail only
# (FEAT-006).
_TARGET_PROVIDERS: dict[TargetService, tuple[ConnectionProvider, ...]] = {
    TargetService.EMAIL: (ConnectionProvider.GOOGLE, ConnectionProvider.MICROSOFT),
    TargetService.CALENDAR: (ConnectionProvider.GOOGLE, ConnectionProvider.MICROSOFT),
    TargetService.STRIPE: (ConnectionProvider.STRIPE,),
}


@dataclass(frozen=True)
class ConnectionGrant:
    """The grant facts an action executor needs, without token material.

    `tokenRef` is deliberately absent: the connector resolves it inside its own
    vault, and this service never sees or passes token material (C-006). The
    status is part of the read so the executor can tell a paused action from a
    revoked one: a revoked grant cancels the action before its provider call,
    while an invalidated grant pauses it and asks for a reconnect (FEAT-006).
    """

    id: str
    provider: ConnectionProvider
    scopes: str
    status: ConnectionStatus


class ConnectionService:
    """List grants, start a consent request, and revoke one grant."""

    def __init__(self, *, database: Database, settings: ConnectionSettings) -> None:
        self._database = database
        self._settings = settings

    async def list_connections(
        self,
        *,
        owner_user_id: str,
        cursor: str | None = None,
        limit: int = 50,
    ) -> ConnectionPage:
        """Return the owner's grants as a cursor page, newest first."""
        _cursor_or_bad_request(cursor)
        async with self._database.session() as session:
            rows = await repository.list_connections(
                session,
                owner_user_id=owner_user_id,
                cursor=cursor,
                limit=limit,
            )
        page_rows = rows[:limit]
        next_cursor = None
        if len(rows) > limit and page_rows:
            last = page_rows[-1]
            next_cursor = encode_cursor(_as_utc(last.connected_at), last.id)
        return ConnectionPage(
            items=[ConnectionView.model_validate(row) for row in page_rows],
            nextCursor=next_cursor,
        )

    async def create_authorization(
        self, *, provider: ConnectionProvider
    ) -> ConnectionAuthorization:
        """Build the provider consent URL a client opens in the system browser."""
        config = self._settings.provider_config(provider)
        if config is None:
            raise ProblemException(
                status=503,
                detail=f"The {provider.value} connection is not configured.",
            )
        return ConnectionAuthorization(
            authorizationUrl=_authorization_url(config),
            expiresAt=utcnow()
            + timedelta(seconds=self._settings.authorization_ttl_seconds),
        )

    async def latest_grant_for(
        self, *, owner_user_id: str, target_service: TargetService
    ) -> ConnectionGrant | None:
        """Return the newest grant that can serve one action, or ``None``.

        A target service with no connected provider, such as the in-product data
        share, needs no grant. The newest grant wins when both Google and
        Microsoft are connected, and its status is returned with it so an
        executor can stop before a provider call and tell a revoked grant from an
        invalidated one. The connector still checks the capability and granted
        scope before any call (C-006, FEAT-006).
        """
        providers = _TARGET_PROVIDERS.get(target_service)
        if not providers:
            return None
        async with self._database.session() as session:
            row = await repository.get_latest_connection_for_providers(
                session,
                owner_user_id=owner_user_id,
                providers=providers,
            )
        if row is None:
            return None
        return ConnectionGrant(
            id=row.id,
            provider=row.provider,
            scopes=row.scopes,
            status=row.status,
        )

    async def mark_provider_unusable(self, connection_id: str) -> bool:
        """Mirror a provider-reported revocation or invalidation (C-006).

        The connector has already made the grant unusable; this keeps the local
        list and the executor's status check consistent until the owner
        reconnects. A repeated event changes nothing.
        """
        async with self._database.unit_of_work() as uow:
            row = await repository.get_connection_by_id(uow.session, connection_id)
            if row is None or row.status is not ConnectionStatus.ACTIVE:
                return False
            repository.mark_provider_unusable(row)
        return True

    async def revoke_connection(self, *, owner_user_id: str, connection_id: str) -> None:
        """Revoke one owned grant and clear its vault reference (NFR-035)."""
        async with self._database.unit_of_work() as uow:
            connection = await repository.get_connection(
                uow.session,
                owner_user_id=owner_user_id,
                connection_id=connection_id,
            )
            if connection is None:
                raise ProblemException(status=404, detail="The connection was not found.")
            # A repeated delete is a no-op with the same 204: the grant is already
            # revoked and its token reference is already cleared.
            if connection.status is not ConnectionStatus.REVOKED:
                repository.mark_revoked(connection, revoked_at=utcnow())


def _authorization_url(config: ProviderAuthorizationConfig) -> str:
    """Compose the provider consent URL from registered configuration.

    ``state`` and PKCE are intentionally absent: the frozen contract places the
    callback, state verification, and token exchange outside this JSON surface,
    and ``services/connectors`` owns their single-use Redis records. Mailing a
    state this service cannot verify would be misleading, so the callback's
    consent start is the dependency recorded in the module report.
    """
    parameters = {
        "response_type": "code",
        "client_id": config.client_id,
        "redirect_uri": config.redirect_uri,
        "scope": config.scopes,
        **config.extra_parameters,
    }
    separator = "&" if "?" in config.authorization_endpoint else "?"
    return f"{config.authorization_endpoint}{separator}{urlencode(parameters)}"


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _cursor_or_bad_request(cursor: str | None) -> None:
    if cursor is not None:
        try:
            decode_cursor(cursor)
        except ValueError as exc:
            raise ProblemException(status=400, detail="The cursor is not valid.") from exc


__all__ = ["ConnectionGrant", "ConnectionService"]
