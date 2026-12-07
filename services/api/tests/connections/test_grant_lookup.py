"""The connector grant read an action executor re-checks (FEAT-006; C-006).

A target service can be served by more than one provider, so the newest
connector grant wins. The read returns the grant whatever its state: the
executor cancels an action for a revoked grant and pauses one whose grant needs
reconnecting, and it must be able to tell the two apart.
"""

from __future__ import annotations

import pytest
from connection_helpers import NOW, create_user, grant, minutes_ago

from app.connections.service import ConnectionService
from app.errors import ProblemException
from app.gateway.connector_client import ConnectorUnavailable
from app.persistence.database import Database
from app.persistence.models.enums import (
    ConnectionProvider,
    ConnectionStatus,
    TargetService,
)


def _service(database: Database, connector) -> ConnectionService:
    return ConnectionService(
        database=database,
        connector=connector,
        callback_url="http://localhost:3000/settings/connections",
    )


async def test_the_newest_grant_for_a_target_service_wins(
    database: Database, connector
) -> None:
    dana = await create_user(database)
    older = grant(
        user_id=dana.id,
        provider="google",
        connected_at=minutes_ago(30),
    )
    newer = grant(
        user_id=dana.id,
        provider="microsoft",
        connected_at=NOW,
    )
    connector.grants = [newer, older]

    result = await _service(database, connector).latest_grant_for(
        owner_user_id=dana.id, target_service=TargetService.EMAIL
    )

    assert result is not None
    assert result.id == newer.id
    assert result.provider is ConnectionProvider.MICROSOFT
    assert result.id != older.id


async def test_a_revoked_grant_is_returned_with_its_state(
    database: Database, connector
) -> None:
    dana = await create_user(database)
    revoked = grant(user_id=dana.id, status="revoked")
    connector.grants = [revoked]

    result = await _service(database, connector).latest_grant_for(
        owner_user_id=dana.id, target_service=TargetService.CALENDAR
    )

    assert result is not None
    assert result.id == revoked.id
    assert result.status is ConnectionStatus.REVOKED


async def test_a_purchase_only_uses_the_stripe_grant(
    database: Database, connector
) -> None:
    dana = await create_user(database)
    connector.grants = [grant(user_id=dana.id, provider="google")]

    assert (
        await _service(database, connector).latest_grant_for(
            owner_user_id=dana.id, target_service=TargetService.STRIPE
        )
        is None
    )

    stripe = grant(
        user_id=dana.id,
        provider="stripe",
        scopes="stripe.charge stripe.refund",
    )
    connector.grants.insert(0, stripe)
    result = await _service(database, connector).latest_grant_for(
        owner_user_id=dana.id, target_service=TargetService.STRIPE
    )

    assert result is not None
    assert result.id == stripe.id
    assert result.scopes == "stripe.charge stripe.refund"


async def test_an_in_product_target_needs_no_grant(
    database: Database, connector
) -> None:
    dana = await create_user(database)
    connector.grants = [grant(user_id=dana.id)]

    assert (
        await _service(database, connector).latest_grant_for(
            owner_user_id=dana.id, target_service=TargetService.NONE
        )
        is None
    )
    assert connector.list_calls == []


async def test_another_owners_grant_is_never_returned(
    database: Database, connector
) -> None:
    dana = await create_user(database)
    jonas = await create_user(database, display_name="Jonas Weber")
    connector.grants = [grant(user_id=jonas.id)]

    assert (
        await _service(database, connector).latest_grant_for(
            owner_user_id=dana.id, target_service=TargetService.EMAIL
        )
        is None
    )


async def test_an_unavailable_connector_is_reported_not_treated_as_no_grant(
    database: Database, connector
) -> None:
    dana = await create_user(database)
    connector.fail(ConnectorUnavailable("no answer"))

    with pytest.raises(ProblemException) as raised:
        await _service(database, connector).latest_grant_for(
            owner_user_id=dana.id, target_service=TargetService.EMAIL
        )

    assert raised.value.status == 503
