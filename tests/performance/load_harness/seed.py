"""Provision and remove the synthetic staging dataset the load scenarios read.

The release process measures the NFRs at staging scale, which needs thousands of
owners, one open owner-shadow thread each, and a pending approval per NFR-003
operation. The product has no public route for creating an owner without a
one-time code per address or for proposing an action outside a model turn, so the
harness provisions those rows directly through the product's own persistence and
domain services:

* owners, shadows, and threads are inserted through the ORM the migrations own;
* bearer sessions are issued through the same ``SessionStore`` the sign-in route
  uses, so a request is authenticated exactly as a product session is;
* approvals are created by ``ActionService.propose`` so policy, the high-risk
  rule, and the approval window are the product's, not a fixture's.

This is fixture provisioning, not the measured path. Every address is fabricated
under the reserved load domain and the whole run is namespaced, so cleanup can
remove exactly what it created and nothing else. Connection rows are optional:
when the staging vault exposes a test-mode grant for the load run, the harness
points each synthetic owner at that opaque vault reference so the Action Executor
can make the provider call NFR-003 measures.
"""

from __future__ import annotations

import asyncio
import dataclasses
import os
import sys
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .accounts import SyntheticAccount, synthetic_email

SESSION_TTL_SECONDS = 1800
"""NFR-019's access-token lifetime; a run must finish inside it."""

CHUNK = 500
"""Concurrent session writes per seed batch.

The pool below is sized for this fan-out: every create or revoke in a batch can
hold its own client connection until it answers.
"""

REDIS_POOL_SIZE = CHUNK * 2
"""Client connections the seeder opens for one batch.

redis-py defaults a client pool to 100 connections, which raises
MaxConnectionsError before a 2x seed when 500 session writes run at once. The
seeder owns this pool and closes it after seeding; no wrapper patches it.
"""


@dataclass(frozen=True)
class SeededApproval:
    """One pending approval and the account whose owner must decide it."""

    approval_id: str
    action_id: str
    account: SyntheticAccount


def add_api_to_path() -> Path:
    """Make ``app`` and the repository packages importable from the harness."""
    repo_root = Path(__file__).resolve().parents[3]
    candidates = (str(repo_root), str(repo_root / "services" / "api"))
    for candidate in candidates:
        if candidate not in sys.path:
            sys.path.insert(0, candidate)
    return repo_root


def _load() -> dict[str, Any]:
    """Import the product modules the seeder uses, after the path is ready."""
    add_api_to_path()
    from app.gateway.principal import SessionStore
    from app.persistence.database import Database
    from app.persistence.models import Connection, Shadow, Thread, ThreadParticipant, User
    from app.persistence.models._common import utcnow
    from app.persistence.models.conversations import Thread as ThreadModel
    from app.persistence.models.enums import (
        ActionClass,
        ConnectionProvider,
        ConnectionStatus,
        DisclosureState,
        ParticipantRole,
        RiskLevel,
        ShadowStatus,
        ShadowTone,
        TargetService,
        ThreadKind,
        ThreadStatus,
        UserLocale,
        UserRole,
        UserStatus,
    )

    return {
        "SessionStore": SessionStore,
        "Database": Database,
        "Connection": Connection,
        "Shadow": Shadow,
        "Thread": Thread,
        "ThreadParticipant": ThreadParticipant,
        "User": User,
        "ThreadModel": ThreadModel,
        "ConnectionProvider": ConnectionProvider,
        "ConnectionStatus": ConnectionStatus,
        "DisclosureState": DisclosureState,
        "ParticipantRole": ParticipantRole,
        "ShadowStatus": ShadowStatus,
        "ShadowTone": ShadowTone,
        "ThreadKind": ThreadKind,
        "ThreadStatus": ThreadStatus,
        "UserLocale": UserLocale,
        "UserRole": UserRole,
        "UserStatus": UserStatus,
        "ActionClass": ActionClass,
        "TargetService": TargetService,
        "RiskLevel": RiskLevel,
        "utcnow": utcnow,
    }


def _proposal_fields() -> set[str]:
    """The proposal fields the harness sets itself, before optional parameters."""
    return {
        "thread_id",
        "owner_user_id",
        "actor_shadow_id",
        "category",
        "target_service",
        "description",
        "risk_level",
        "reversible",
        "cost_cents",
        "scope",
        "idempotency_key",
        "parameters",
    }


def _redis_client(redis_url: str) -> Any:
    import redis.asyncio as redis

    return redis.from_url(
        redis_url,
        decode_responses=True,
        max_connections=REDIS_POOL_SIZE,
    )


async def _close_redis(client: Any) -> None:
    close = getattr(client, "aclose", None) or client.close
    result = close()
    if asyncio.iscoroutine(result):
        await result


async def seed_accounts(
    *,
    database_url: str,
    redis_url: str,
    count: int,
    run_id: str,
    session_ttl_seconds: int = SESSION_TTL_SECONDS,
) -> list[SyntheticAccount]:
    """Create ``count`` synthetic owners with one open owner-shadow thread each.

    The access session covers the declared lifetime from now; the caller checks
    that the measured windows end before it expires and re-issues sessions between
    scenarios when a long run needs it.
    """
    if count < 1:
        raise ValueError("the load run needs at least one synthetic account")

    modules = _load()
    Database = modules["Database"]
    User = modules["User"]
    Shadow = modules["Shadow"]
    Thread = modules["Thread"]
    ThreadParticipant = modules["ThreadParticipant"]
    utcnow = modules["utcnow"]

    database = Database(database_url)
    now = utcnow()
    model_version = os.environ.get("SHADOW_MODEL_VERSION", "load-harness")

    created = [
        (
            str(uuid.uuid4()),
            str(uuid.uuid4()),
            str(uuid.uuid4()),
            synthetic_email(run_id, index),
        )
        for index in range(count)
    ]
    try:
        # One transaction keeps a partially seeded run from leaving orphan rows
        # when a later insert fails; the runner also cleans by run id as a guard.
        # Flush each FK level so SQLAlchemy's insert order cannot put a
        # participant row ahead of the user or thread it names.
        async with database.unit_of_work() as uow:
            for index, (user_id, _, _, email) in enumerate(created):
                uow.session.add(
                    User(
                        id=user_id,
                        display_name=f"Load {run_id} {index}",
                        email=email,
                        photo_url=None,
                        locale=modules["UserLocale"].EN_US,
                        time_zone="UTC",
                        role=modules["UserRole"].USER,
                        age_attested_at=now,
                        status=modules["UserStatus"].ACTIVE,
                        created_at=now,
                    )
                )
            await uow.session.flush()
            for index, (user_id, shadow_id, thread_id, _) in enumerate(created):
                uow.session.add(
                    Shadow(
                        id=shadow_id,
                        user_id=user_id,
                        name=f"Shadow {index}",
                        tone=modules["ShadowTone"].PLAIN,
                        status=modules["ShadowStatus"].ACTIVE,
                        model_version=model_version,
                        created_at=now,
                    )
                )
                uow.session.add(
                    Thread(
                        id=thread_id,
                        kind=modules["ThreadKind"].OWNER_SHADOW,
                        status=modules["ThreadStatus"].ACTIVE,
                        disclosure_state=modules["DisclosureState"].LABELED,
                        created_at=now,
                        last_message_at=now,
                    )
                )
            await uow.session.flush()
            for user_id, _, thread_id, _ in created:
                uow.session.add(
                    ThreadParticipant(
                        id=str(uuid.uuid4()),
                        thread_id=thread_id,
                        user_id=user_id,
                        role=modules["ParticipantRole"].OWNER,
                        joined_at=now,
                    )
                )
            await uow.session.flush()
    finally:
        await database.dispose()

    redis_client = _redis_client(redis_url)
    sessions = modules["SessionStore"](redis_client, ttl_seconds=session_ttl_seconds)
    expires_at = datetime.now(UTC) + timedelta(seconds=session_ttl_seconds)
    issued: list[tuple[str, str]] = []
    try:
        for start in range(0, len(created), CHUNK):
            batch = created[start : start + CHUNK]
            tokens = await asyncio.gather(
                *(
                    sessions.create(
                        user_id=user_id,
                        role=modules["UserRole"].USER,
                        second_factor=False,
                    )
                    for user_id, _, _, _ in batch
                )
            )
            issued.extend((token, principal.sessionId) for token, principal in tokens)
    finally:
        await _close_redis(redis_client)

    return [
        SyntheticAccount(
            index=index,
            user_id=user_id,
            shadow_id=shadow_id,
            thread_id=thread_id,
            email=email,
            token=issued[index][0],
            token_expires_at=expires_at,
        )
        for index, (user_id, shadow_id, thread_id, email) in enumerate(created)
    ]


async def reissue_sessions(
    *,
    redis_url: str,
    accounts: Sequence[SyntheticAccount],
    session_ttl_seconds: int = SESSION_TTL_SECONDS,
) -> list[SyntheticAccount]:
    """Mint a fresh access session for every account between measured windows."""
    modules = _load()
    redis_client = _redis_client(redis_url)
    sessions = modules["SessionStore"](redis_client, ttl_seconds=session_ttl_seconds)
    expires_at = datetime.now(UTC) + timedelta(seconds=session_ttl_seconds)
    tokens: list[str] = []
    try:
        # Retire the previous window's sessions so only one is live per account.
        for start in range(0, len(accounts), CHUNK):
            await asyncio.gather(
                *(
                    sessions.revoke(account.token)
                    for account in accounts[start : start + CHUNK]
                )
            )
        for start in range(0, len(accounts), CHUNK):
            batch = accounts[start : start + CHUNK]
            issued = await asyncio.gather(
                *(
                    sessions.create(
                        user_id=account.user_id,
                        role=modules["UserRole"].USER,
                        second_factor=False,
                    )
                    for account in batch
                )
            )
            tokens.extend(token for token, _ in issued)
    finally:
        await _close_redis(redis_client)
    return [
        dataclasses.replace(account, token=token, token_expires_at=expires_at)
        for account, token in zip(accounts, tokens, strict=True)
    ]


async def seed_connections(
    *,
    database_url: str,
    accounts: Sequence[SyntheticAccount],
    provider: str,
    scopes: str,
    token_ref: str,
) -> None:
    """Point every synthetic owner at the staging test-mode vault reference.

    ``token_ref`` is an opaque vault handle, never a provider token. It is read
    from the staging environment and never written to the report or a log line.
    """
    modules = _load()
    Database = modules["Database"]
    Connection = modules["Connection"]
    provider_value = modules["ConnectionProvider"](provider)
    database = Database(database_url)
    now = modules["utcnow"]()
    try:
        for start in range(0, len(accounts), CHUNK):
            async with database.unit_of_work() as uow:
                for account in accounts[start : start + CHUNK]:
                    uow.session.add(
                        Connection(
                            id=str(uuid.uuid4()),
                            user_id=account.user_id,
                            provider=provider_value,
                            scopes=scopes,
                            status=modules["ConnectionStatus"].ACTIVE,
                            token_ref=token_ref,
                            connected_at=now,
                            revoked_at=None,
                        )
                    )
    finally:
        await database.dispose()


async def seed_approvals(
    *,
    database_url: str,
    accounts: Sequence[SyntheticAccount],
    count: int,
    run_id: str,
    parameters: dict[str, Any] | None = None,
    concurrency: int = 8,
) -> list[SeededApproval]:
    """Create pending high-risk proposals through ``ActionService.propose``.

    A high-risk scheduling proposal always needs approval under FEAT-007, so the
    policy's allow decision still records an Approval with the declared window.
    """
    if count < 1:
        raise ValueError("NFR-003 needs at least one pending approval")
    if not accounts:
        raise ValueError("NFR-003 needs at least one connected account")

    modules = _load()
    from app.actions.service import ActionProposalInput, ActionService
    from app.persistence.database import Database

    database = Database(database_url)
    service = ActionService(database=database)
    input_fields = {field.name for field in dataclasses.fields(ActionProposalInput)}
    known = _proposal_fields()
    if parameters is None:
        known.discard("parameters")
    required = {
        field.name
        for field in dataclasses.fields(ActionProposalInput)
        if field.default is dataclasses.MISSING
        and field.default_factory is dataclasses.MISSING
        and field.name not in known
    }
    if required:
        raise ValueError(
            "the C-003 proposal now requires fields this harness does not set: "
            f"{', '.join(sorted(required))}; pass the phase's parameters through "
            "UMBRA_LOAD_ACTION_PARAMETERS"
        )
    semaphore = asyncio.Semaphore(max(1, concurrency))
    results: list[SeededApproval] = []

    async def propose(index: int) -> None:
        account = accounts[index % len(accounts)]
        kwargs: dict[str, Any] = {
            "thread_id": account.thread_id,
            "owner_user_id": account.user_id,
            "actor_shadow_id": account.shadow_id,
            "category": modules["ActionClass"].SCHEDULING,
            "target_service": modules["TargetService"].CALENDAR,
            "description": f"Load test appointment {run_id} {index}",
            "risk_level": modules["RiskLevel"].HIGH,
            "reversible": True,
            "cost_cents": 0,
            "idempotency_key": f"load:{run_id}:{index}",
        }
        if "parameters" in input_fields and parameters is not None:
            kwargs["parameters"] = parameters
        async with semaphore:
            result = await service.propose(ActionProposalInput(**kwargs))
        if result.approval is None:
            raise RuntimeError(
                "the policy did not create an approval for a high-risk proposal"
            )
        results.append(
            SeededApproval(
                approval_id=result.approval.id,
                action_id=result.action.id,
                account=account,
            )
        )

    try:
        await asyncio.gather(*(propose(index) for index in range(count)))
    finally:
        await database.dispose()

    return results


async def cleanup(
    *,
    database_url: str,
    redis_url: str | None,
    accounts: Sequence[SyntheticAccount],
) -> None:
    """Remove the synthetic sessions, actions, threads, connections, and owners."""
    if not accounts:
        return
    if redis_url:
        modules = _load()
        redis_client = _redis_client(redis_url)
        sessions = modules["SessionStore"](redis_client, ttl_seconds=SESSION_TTL_SECONDS)
        try:
            for start in range(0, len(accounts), CHUNK):
                await asyncio.gather(
                    *(
                        sessions.revoke(account.token)
                        for account in accounts[start : start + CHUNK]
                    )
                )
        finally:
            await _close_redis(redis_client)

    modules = _load()
    database = modules["Database"](database_url)
    try:
        await _delete_rows(database, [account.user_id for account in accounts])
    finally:
        await database.dispose()


async def cleanup_run(*, database_url: str, run_id: str) -> int:
    """Remove a synthetic dataset by run id after an interrupted job.

    Sessions live in Redis and expire within the access-token lifetime, so a
    killed job's remaining cleanup is the namespaced database rows.
    """
    modules = _load()
    from sqlalchemy import select

    database = modules["Database"](database_url)
    try:
        async with database.session() as session:
            result = await session.execute(
                select(modules["User"].id).where(
                    modules["User"].email.like(f"load.{run_id}.%@load.umbra.test")
                )
            )
            user_ids = [row[0] for row in result]
        if not user_ids:
            return 0
        await _delete_rows(database, user_ids)
        return len(user_ids)
    finally:
        await database.dispose()


async def _delete_rows(database: Any, user_ids: Sequence[str]) -> None:
    """Delete the rows a run owns, in foreign-key-safe order."""
    from sqlalchemy import delete, select

    modules = _load()
    for start in range(0, len(user_ids), CHUNK):
        batch = user_ids[start : start + CHUNK]
        async with database.unit_of_work() as uow:
            await uow.session.execute(
                delete(modules["ThreadModel"]).where(
                    modules["ThreadModel"].id.in_(
                        select(modules["ThreadParticipant"].thread_id).where(
                            modules["ThreadParticipant"].user_id.in_(batch)
                        )
                    )
                )
            )
            await uow.session.execute(
                delete(modules["Connection"]).where(
                    modules["Connection"].user_id.in_(batch)
                )
            )
            # Approvals and messages cascade from the action and thread rows.
            from app.persistence.models import Action

            await uow.session.execute(
                delete(Action).where(Action.owner_user_id.in_(batch))
            )
            await uow.session.execute(
                delete(modules["User"]).where(modules["User"].id.in_(batch))
            )


__all__ = [
    "SESSION_TTL_SECONDS",
    "SeededApproval",
    "add_api_to_path",
    "cleanup",
    "cleanup_run",
    "reissue_sessions",
    "seed_accounts",
    "seed_approvals",
    "seed_connections",
]