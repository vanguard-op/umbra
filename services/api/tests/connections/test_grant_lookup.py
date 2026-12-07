"""The grant read an action executor re-checks (FEAT-006; C-006).

A target service can be served by more than one provider, so the newest grant
wins. The read returns the grant whatever its state: the executor cancels an
action for a revoked grant and pauses one whose grant needs reconnecting, and it
must be able to tell the two apart.
"""

from __future__ import annotations

from connection_helpers import NOW, create_connection, create_user, minutes_ago

from app.connections.config import ConnectionSettings
from app.connections.service import ConnectionService
from app.persistence.database import Database
from app.persistence.models.enums import (
    ConnectionProvider,
    ConnectionStatus,
    TargetService,
)


def _service(database: Database) -> ConnectionService:
    return ConnectionService(
        database=database, settings=ConnectionSettings(_env_file=None)
    )


async def test_the_newest_grant_for_a_target_service_wins(database: Database) -> None:
    dana = await create_user(database)
    older = await create_connection(
        database,
        user_id=dana.id,
        provider=ConnectionProvider.GOOGLE,
        connected_at=minutes_ago(30),
    )
    newer = await create_connection(
        database,
        user_id=dana.id,
        provider=ConnectionProvider.MICROSOFT,
        connected_at=NOW,
    )

    grant = await _service(database).latest_grant_for(
        owner_user_id=dana.id, target_service=TargetService.EMAIL
    )

    assert grant is not None
    assert grant.id == newer.id
    assert grant.provider is ConnectionProvider.MICROSOFT
    assert grant.id != older.id


async def test_a_revoked_grant_is_returned_with_its_state(database: Database) -> None:
    dana = await create_user(database)
    revoked = await create_connection(
        database, user_id=dana.id, status=ConnectionStatus.REVOKED, token_ref=None
    )

    grant = await _service(database).latest_grant_for(
        owner_user_id=dana.id, target_service=TargetService.CALENDAR
    )

    assert grant is not None
    assert grant.id == revoked.id
    assert grant.status is ConnectionStatus.REVOKED


async def test_a_purchase_only_uses_the_stripe_grant(database: Database) -> None:
    dana = await create_user(database)
    await create_connection(
        database, user_id=dana.id, provider=ConnectionProvider.GOOGLE
    )

    assert (
        await _service(database).latest_grant_for(
            owner_user_id=dana.id, target_service=TargetService.STRIPE
        )
        is None
    )

    stripe = await create_connection(
        database,
        user_id=dana.id,
        provider=ConnectionProvider.STRIPE,
        scopes="stripe.charge stripe.refund",
    )
    grant = await _service(database).latest_grant_for(
        owner_user_id=dana.id, target_service=TargetService.STRIPE
    )

    assert grant is not None
    assert grant.id == stripe.id
    assert grant.scopes == "stripe.charge stripe.refund"


async def test_an_in_product_target_needs_no_grant(database: Database) -> None:
    dana = await create_user(database)
    await create_connection(database, user_id=dana.id)

    assert (
        await _service(database).latest_grant_for(
            owner_user_id=dana.id, target_service=TargetService.NONE
        )
        is None
    )


async def test_another_owners_grant_is_never_returned(database: Database) -> None:
    dana = await create_user(database)
    jonas = await create_user(database, display_name="Jonas Weber")
    await create_connection(database, user_id=jonas.id)

    assert (
        await _service(database).latest_grant_for(
            owner_user_id=dana.id, target_service=TargetService.EMAIL
        )
        is None
    )