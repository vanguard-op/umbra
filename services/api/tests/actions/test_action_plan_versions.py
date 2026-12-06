"""Action parameters, immutable versions, and the approval binding (C-001 rev 11).

The persistence path stores a category payload with the plan, keeps the
proposed version immutable, appends one approved version on an owner edit, and
projects the authenticating purchase state (FEAT-006, FEAT-007, FEAT-008).
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import httpx
import pytest
from action_helpers import (
    create_thread,
    create_user,
    default_parameters,
    propose,
    set_rule,
)
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from alembic import command
from app.actions.schemas import validate_parameters
from app.actions.service import ActionService
from app.errors import ProblemException
from app.persistence.database import Database
from app.persistence.models.actions import Action
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    PolicyDecision,
    TargetService,
)

API_ROOT = Path(__file__).resolve().parents[2]
_HEAD = "0017_action_plan_versions"
_PREVIOUS = "0016_connections"


@pytest.mark.parametrize(
    "category",
    [
        ActionClass.MESSAGING,
        ActionClass.SCHEDULING,
        ActionClass.PURCHASE,
        ActionClass.DATA_SHARE,
    ],
)
async def test_the_category_parameters_and_proposed_version_round_trip(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
    category: ActionClass,
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    cost_cents = 2500 if category is ActionClass.PURCHASE else 0

    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=category,
        cost_cents=cost_cents,
    )
    expected = validate_parameters(
        category, default_parameters(category, cost_cents=cost_cents)
    )

    assert result.action.parameters == expected
    assert len(result.action.versions) == 1
    version = result.action.versions[0]
    assert version.versionNumber == 1
    assert version.source == "proposed"
    assert version.parameters == expected
    assert version.costCents == result.action.costCents
    assert version.description == result.action.description

    headers = await auth(dana.id)
    read = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert read.status_code == 200
    assert read.json()["parameters"] == expected
    assert read.json()["versions"][0]["parameters"] == expected

    listed = await client.get("/v1/actions", headers=headers)
    assert listed.json()["items"][0]["parameters"] == expected
    assert listed.json()["items"][0]["versions"][0]["versionNumber"] == 1


async def test_a_purchase_plan_names_stripe_and_matches_the_cost(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    parameters = {"merchant": "The Ivy", "amountCents": 2500, "currency": "USD"}

    with pytest.raises(ProblemException) as wrong_target:
        await propose(
            service,
            database,
            owner=dana,
            thread=thread,
            category=ActionClass.PURCHASE,
            target_service=TargetService.CALENDAR,
            cost_cents=2500,
            parameters=parameters,
        )
    assert wrong_target.value.status == 422

    with pytest.raises(ProblemException) as wrong_amount:
        await propose(
            service,
            database,
            owner=dana,
            thread=thread,
            category=ActionClass.PURCHASE,
            cost_cents=2400,
            parameters=parameters,
        )
    assert wrong_amount.value.status == 422

    with pytest.raises(ProblemException) as missing_merchant:
        await propose(
            service,
            database,
            owner=dana,
            thread=thread,
            category=ActionClass.PURCHASE,
            cost_cents=2500,
            parameters={"amountCents": 2500, "currency": "USD"},
        )
    assert missing_merchant.value.status == 422


async def test_an_approval_binds_the_plan_it_showed(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
    )
    parameters = {"merchant": "The Ivy", "amountCents": 2500, "currency": "USD"}
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
        parameters=parameters,
    )
    assert result.approval is not None
    headers = await auth(dana.id)

    listed = await client.get("/v1/approvals", headers=headers)
    shown = listed.json()["items"][0]["action"]
    assert shown["parameters"] == parameters
    assert shown["versions"][0]["parameters"] == parameters
    assert shown["versions"][0]["costCents"] == 2500

    decision = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "note": "Pay it."},
        headers={**headers, "Idempotency-Key": "bind-plan"},
    )

    assert decision.status_code == 200, decision.text
    body = decision.json()
    assert "previousAction" not in body
    assert body["action"]["parameters"] == parameters
    assert body["action"]["costCents"] == 2500
    assert len(body["action"]["versions"]) == 1
    assert body["action"]["versions"][0]["source"] == "proposed"


async def test_a_scheduling_edit_replaces_the_time_and_keeps_both_versions(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
    )
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.SCHEDULING,
    )
    assert result.approval is not None
    proposed = result.action.parameters
    assert proposed is not None
    headers = await auth(dana.id)

    decision = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={
            "status": "approved",
            "edits": {
                "parameters": {
                    "startsAt": "2027-01-01T19:00:00Z",
                    "endsAt": "2027-01-01T21:00:00Z",
                }
            },
        },
        headers={**headers, "Idempotency-Key": "edit-schedule"},
    )

    assert decision.status_code == 200, decision.text
    action = decision.json()["action"]
    assert action["parameters"]["startsAt"] == "2027-01-01T19:00:00Z"
    assert action["parameters"]["endsAt"] == "2027-01-01T21:00:00Z"
    assert action["parameters"]["title"] == proposed["title"]
    assert action["parameters"]["participants"] == proposed["participants"]
    assert len(action["versions"]) == 2
    assert action["versions"][0]["parameters"] == proposed
    assert action["versions"][1]["parameters"] == action["parameters"]
    assert action["versions"][1]["source"] == "approved"


async def test_an_owner_edit_appends_an_approved_version_and_preserves_the_proposed(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
    )
    proposed = {"merchant": "The Ivy", "amountCents": 2500, "currency": "USD"}
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
        parameters=proposed,
        description="Book the Ivy for two.",
    )
    assert result.approval is not None
    headers = await auth(dana.id)

    decision = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={
            "status": "approved",
            "edits": {
                "description": "Book the Ivy for four.",
                "parameters": {"amountCents": 3000},
            },
        },
        headers={**headers, "Idempotency-Key": "edit-version"},
    )

    assert decision.status_code == 200, decision.text
    action = decision.json()["action"]
    assert action["description"] == "Book the Ivy for four."
    assert action["parameters"] == {
        "merchant": "The Ivy",
        "amountCents": 3000,
        "currency": "USD",
    }
    assert action["costCents"] == 3000
    assert len(action["versions"]) == 2
    proposed_version, approved_version = action["versions"]
    assert proposed_version == {
        "versionNumber": 1,
        "source": "proposed",
        "description": "Book the Ivy for two.",
        "parameters": proposed,
        "costCents": 2500,
        "createdAt": proposed_version["createdAt"],
    }
    assert approved_version["versionNumber"] == 2
    assert approved_version["source"] == "approved"
    assert approved_version["description"] == "Book the Ivy for four."
    assert approved_version["parameters"] == action["parameters"]
    assert approved_version["costCents"] == 3000

    read = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert read.json()["versions"] == action["versions"]
    approvals = await client.get("/v1/approvals", headers=headers)
    assert approvals.json()["items"][0]["action"]["versions"] == action["versions"]


async def test_an_edit_names_only_fields_the_category_carries(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
    )
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
    )
    assert result.approval is not None
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={
            "status": "approved",
            "edits": {"parameters": {"title": "Not a purchase field"}},
        },
        headers={**headers, "Idempotency-Key": "wrong-category-edit"},
    )

    assert response.status_code == 422
    listed = await client.get("/v1/approvals", headers=headers)
    assert listed.json()["items"][0]["approval"]["status"] == "pending"
    read = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert len(read.json()["versions"]) == 1


async def test_an_authenticating_purchase_is_projected(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
    )
    async with database.session() as session:
        action = await session.get(Action, result.action.id)
        assert action is not None
        action.status = ActionStatus.AUTHENTICATING
        await session.commit()
    headers = await auth(dana.id)

    read = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert read.status_code == 200
    assert read.json()["status"] == "authenticating"

    filtered = await client.get(
        "/v1/actions?status=authenticating", headers=headers
    )
    assert [item["id"] for item in filtered.json()["items"]] == [result.action.id]


def _alembic_config(url: str) -> Config:
    config = Config(str(API_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    return config


def test_action_plan_migration_backfills_existing_rows_and_accepts_new_values(
    tmp_path: Path,
) -> None:
    url = f"sqlite:///{tmp_path / 'umbra.sqlite3'}"
    config = _alembic_config(url)
    command.upgrade(config, _PREVIOUS)

    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO users ("
                    "id, display_name, email, photo_url, locale, role,"
                    " age_attested_at, status, created_at"
                    ") VALUES ("
                    "'user-1', 'Dana Whitfield', 'dana@example.com', NULL,"
                    " 'en-US', 'user', '2026-01-01 00:00:00', 'active',"
                    " '2026-01-01 00:00:00'"
                    ")"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO shadows ("
                    "id, user_id, name, tone, status, model_version, created_at"
                    ") VALUES ("
                    "'shadow-1', 'user-1', 'Dana', 'plain', 'active',"
                    " 'test-model', '2026-01-01 00:00:00'"
                    ")"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO threads ("
                    "id, kind, status, disclosure_state, created_at, last_message_at"
                    ") VALUES ("
                    "'thread-1', 'owner_shadow', 'active', 'labeled',"
                    " '2026-01-01 00:00:00', '2026-01-01 00:00:00'"
                    ")"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO actions ("
                    "id, thread_id, actor_shadow_id, owner_user_id, category,"
                    " target_service, description, risk_level, status, reversible,"
                    " cost_cents, external_reference, idempotency_key, created_at,"
                    " executed_at"
                    ") VALUES ("
                    "'action-1', 'thread-1', 'shadow-1', 'user-1', 'purchase',"
                    " 'none', 'Buy the deposit.', 'low', 'proposed', 1,"
                    " 2500, NULL, 'legacy-key', '2026-01-01 00:00:00', NULL"
                    ")"
                )
            )

        command.upgrade(config, _HEAD)

        inspector = inspect(engine)
        columns = {column["name"]: column for column in inspector.get_columns("actions")}
        with engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE actions SET status = 'authenticating',"
                    " target_service = 'stripe' WHERE id = 'action-1'"
                )
            )
            row = connection.execute(
                text(
                    "SELECT description, cost_cents, parameters, versions"
                    " FROM actions WHERE id = 'action-1'"
                )
            ).one()
    finally:
        engine.dispose()

    assert columns["parameters"]["nullable"] is False
    assert columns["versions"]["nullable"] is False
    assert row[0] == "Buy the deposit."
    assert row[1] == 2500
    assert json.loads(row[2]) == {}
    versions = json.loads(row[3])
    assert len(versions) == 1
    assert versions[0]["versionNumber"] == 1
    assert versions[0]["source"] == "proposed"
    assert versions[0]["description"] == "Buy the deposit."
    assert versions[0]["parameters"] == {}
    assert versions[0]["costCents"] == 2500
    assert datetime.fromisoformat(versions[0]["createdAt"]).tzinfo is not None
