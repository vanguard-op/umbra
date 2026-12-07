"""Connected-account rules (C-001; FEAT-006, Screen 14).

The connector service owns every grant and its token material (C-006). This
service asks it to start consent, lists the grants it holds, reads the grant an
action needs, and asks it to revoke one. It never mints OAuth state, builds a
provider consent URL, inserts a local grant, or sees token material.

A local row exists only as a mirror of a grant a provider lifecycle event names.
The connector remains the authority for that grant's state, so every read here
asks the connector rather than trusting the mirror.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.connections import repository
from app.connections.pagination import decode_cursor, encode_cursor
from app.connections.schemas import (
    ConnectionAuthorization,
    ConnectionPage,
    ConnectionView,
)
from app.errors import ProblemException
from app.gateway.connector_client import ConnectorProblem, ConnectorUnavailable
from app.gateway.connector_contract import (
    ConnectionAuthorizationHandoffModel,
    ConnectionAuthorizationRequestModel,
    GrantListModel,
    GrantViewModel,
)
from app.persistence.database import Database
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

_DEPENDENCY_DOWN = "The connection service is unavailable right now."
_NOT_FOUND = "The connection was not found."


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


class ConnectorConnections(Protocol):
    """The C-006 grant surface this service depends on."""

    async def create_connection_authorization(
        self, request: ConnectionAuthorizationRequestModel
    ) -> ConnectionAuthorizationHandoffModel: ...

    async def list_connections(self, *, user_id: str) -> GrantListModel: ...

    async def revoke_connection(self, connection_id: str) -> None: ...


class ConnectionService:
    """List grants, start a consent request, read a grant, and revoke one."""

    def __init__(
        self,
        *,
        database: Database,
        connector: ConnectorConnections,
        callback_url: str,
    ) -> None:
        self._database = database
        self._connector = connector
        self._callback_url = callback_url

    async def list_connections(
        self,
        *,
        owner_user_id: str,
        cursor: str | None = None,
        limit: int = 50,
    ) -> ConnectionPage:
        """Return the owner's connector grants as a cursor page, newest first."""
        cursor_key = _cursor_key_or_bad_request(cursor)
        grants = await self._grants(owner_user_id)
        # C-001 pages newest first whatever order the connector returns.
        grants = sorted(
            grants, key=lambda grant: (grant.connected_at, grant.id), reverse=True
        )
        if cursor_key is not None:
            timestamp, identifier = cursor_key
            grants = [
                grant
                for grant in grants
                if grant.connected_at < timestamp
                or (
                    grant.connected_at == timestamp
                    and grant.id < identifier
                )
            ]
        page_rows = grants[:limit]
        next_cursor = None
        if len(grants) > limit and page_rows:
            last = page_rows[-1]
            next_cursor = encode_cursor(last.connected_at, last.id)
        return ConnectionPage(
            items=[ConnectionView.model_validate(grant) for grant in page_rows],
            nextCursor=next_cursor,
        )

    async def create_authorization(
        self, *, owner_user_id: str, provider: ConnectionProvider
    ) -> ConnectionAuthorization:
        """Ask the connector for a signed provider consent handoff."""
        request = ConnectionAuthorizationRequestModel(
            ownerUserId=owner_user_id,
            provider=provider.value,
            callbackUrl=self._callback_url,
        )
        try:
            handoff = await self._connector.create_connection_authorization(request)
        except ConnectorUnavailable as exc:
            raise ProblemException(status=503, detail=_DEPENDENCY_DOWN) from exc
        except ConnectorProblem as exc:
            raise _problem(exc) from exc
        return ConnectionAuthorization(
            authorizationUrl=handoff.authorization_url,
            expiresAt=handoff.expires_at,
        )

    async def latest_grant_for(
        self, *, owner_user_id: str, target_service: TargetService
    ) -> ConnectionGrant | None:
        """Return the newest connector grant that can serve one action.

        A target service with no connected provider, such as the in-product data
        share, needs no grant. The newest connector grant whose provider can
        serve the target wins. Its status is
        returned with it so an executor can stop before a provider call and tell
        a revoked grant from an invalidated one. The connector still checks the
        capability and granted scope before any call (C-006, FEAT-006).
        """
        providers = _TARGET_PROVIDERS.get(target_service)
        if not providers:
            return None
        grants = sorted(
            await self._grants(owner_user_id),
            key=lambda grant: (grant.connected_at, grant.id),
            reverse=True,
        )
        for grant in grants:
            provider = ConnectionProvider(grant.provider)
            if provider in providers:
                return ConnectionGrant(
                    id=grant.id,
                    provider=provider,
                    scopes=grant.scopes,
                    status=ConnectionStatus(grant.status),
                )
        return None

    async def mark_provider_unusable(self, connection_id: str) -> bool:
        """Mirror a provider-reported revocation or invalidation (C-006).

        The connector has already made the grant unusable and remains the
        authority for its state. This only keeps a local mirror row consistent
        for the action log. A repeated event changes nothing.
        """
        async with self._database.unit_of_work() as uow:
            row = await repository.get_connection_by_id(uow.session, connection_id)
            if row is None or row.status is not ConnectionStatus.ACTIVE:
                return False
            repository.mark_provider_unusable(row)
        return True

    async def revoke_connection(self, *, owner_user_id: str, connection_id: str) -> None:
        """Ask the connector to revoke one owned grant (NFR-035).

        The grant is read from the connector first so a connection belonging to
        another owner is never named in the DELETE. The connector deletes the
        vault reference immediately; the local mirror is not an authority and is
        not rewritten here.
        """
        grants = await self._grants(owner_user_id)
        if not any(grant.id == connection_id for grant in grants):
            raise ProblemException(status=404, detail=_NOT_FOUND)
        try:
            await self._connector.revoke_connection(connection_id)
        except ConnectorUnavailable as exc:
            raise ProblemException(status=503, detail=_DEPENDENCY_DOWN) from exc
        except ConnectorProblem as exc:
            raise _problem(exc) from exc

    async def _grants(self, owner_user_id: str) -> list[GrantViewModel]:
        try:
            page = await self._connector.list_connections(user_id=owner_user_id)
        except ConnectorUnavailable as exc:
            raise ProblemException(status=503, detail=_DEPENDENCY_DOWN) from exc
        except ConnectorProblem as exc:
            raise _problem(exc) from exc
        return page.items


def _problem(problem: ConnectorProblem) -> ProblemException:
    """Translate one typed C-006 refusal into the C-001 failure surface."""
    if problem.status == 404:
        return ProblemException(status=404, detail=_NOT_FOUND)
    if problem.status == 409:
        return ProblemException(
            status=409, detail="The connection cannot be changed right now."
        )
    if problem.status in {400, 422}:
        return ProblemException(
            status=422, detail="The connection request is not valid."
        )
    if problem.status == 429:
        headers = (
            {"Retry-After": str(problem.retry_after)}
            if problem.retry_after is not None
            else None
        )
        return ProblemException(
            status=429,
            detail="Too many connection requests. Try again shortly.",
            headers=headers,
        )
    return ProblemException(status=503, detail=_DEPENDENCY_DOWN)


def _cursor_key_or_bad_request(cursor: str | None) -> tuple[datetime, str] | None:
    if cursor is None:
        return None
    try:
        return decode_cursor(cursor)
    except ValueError as exc:
        raise ProblemException(status=400, detail="The cursor is not valid.") from exc



__all__ = ["ConnectionGrant", "ConnectionService", "ConnectorConnections"]
