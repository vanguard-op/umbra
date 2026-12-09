"""Async SQLAlchemy access to the ``actions`` and ``approvals`` tables (C-001).

This is the only module that reads or writes the two action tables. Every query
that returns an owner-scoped row filters by the caller's identifier in SQL, so a
row is never fetched and ownership-checked in Python.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import and_, case, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.actions.models import Action, Approval
from app.actions.pagination import decode_cursor
from app.persistence.models.enums import (
    ActionClass,
    ActionStatus,
    ApprovalStatus,
)


def _apply_cursor(
    statement: object,
    *,
    timestamp_column: object,
    identifier_column: object,
    cursor: str | None,
) -> object:
    if cursor is None:
        return statement
    timestamp, identifier = decode_cursor(cursor)
    return statement.where(
        or_(
            timestamp_column < timestamp,
            and_(timestamp_column == timestamp, identifier_column < identifier),
        )
    )


async def get_action(
    session: AsyncSession, *, owner_user_id: str, action_id: str
) -> Action | None:
    """Return one action the caller owns."""
    return await session.scalar(
        select(Action).where(
            Action.id == action_id,
            Action.owner_user_id == owner_user_id,
        )
    )


async def get_action_by_external_reference(
    session: AsyncSession, *, external_reference: str
) -> Action | None:
    """Return the action a provider reference names, newest first.

    The provider-lifecycle relay has no owner session: it maps a verified
    provider event to the action whose external reference it carries (C-006).
    The newest action wins if a reference is reused, and an unknown reference
    simply changes nothing.
    """
    return await session.scalar(
        select(Action)
        .where(Action.external_reference == external_reference)
        .order_by(Action.created_at.desc(), Action.id.desc())
        .limit(1)
    )


async def get_action_by_idempotency_key(
    session: AsyncSession, idempotency_key: str
) -> Action | None:
    """Return the action a repeated proposal already created, if any."""
    return await session.scalar(
        select(Action).where(Action.idempotency_key == idempotency_key)
    )


async def get_approval_for_action(
    session: AsyncSession, action_id: str
) -> Approval | None:
    return await session.scalar(
        select(Approval).where(Approval.action_id == action_id)
    )


async def get_approval_with_action(
    session: AsyncSession, *, owner_user_id: str, approval_id: str
) -> tuple[Approval, Action] | None:
    """Return an approval and its action only when the caller owns the approval."""
    row = (
        await session.execute(
            select(Approval, Action)
            .join(Action, Action.id == Approval.action_id)
            .where(
                Approval.id == approval_id,
                Approval.owner_user_id == owner_user_id,
            )
        )
    ).first()
    if row is None:
        return None
    return row[0], row[1]


def _action_filters(
    statement: object,
    *,
    owner_user_id: str,
    statuses: Sequence[ActionStatus] | None,
    category: ActionClass | None,
    from_at: datetime | None,
    to_at: datetime | None,
) -> object:
    statement = statement.where(Action.owner_user_id == owner_user_id)
    if statuses:
        statement = statement.where(Action.status.in_(list(statuses)))
    if category is not None:
        statement = statement.where(Action.category == category)
    if from_at is not None:
        statement = statement.where(Action.created_at >= from_at)
    if to_at is not None:
        statement = statement.where(Action.created_at <= to_at)
    return statement


async def list_actions(
    session: AsyncSession,
    *,
    owner_user_id: str,
    statuses: Sequence[ActionStatus] | None,
    category: ActionClass | None,
    from_at: datetime | None,
    to_at: datetime | None,
    cursor: str | None,
    limit: int,
) -> list[Action]:
    """Return one owner-scoped action page, newest first."""
    statement = _action_filters(
        select(Action),
        owner_user_id=owner_user_id,
        statuses=statuses,
        category=category,
        from_at=from_at,
        to_at=to_at,
    )
    statement = _apply_cursor(
        statement,
        timestamp_column=Action.created_at,
        identifier_column=Action.id,
        cursor=cursor,
    )
    statement = statement.order_by(Action.created_at.desc(), Action.id.desc()).limit(limit + 1)
    return list((await session.scalars(statement)).all())


async def list_approvals(
    session: AsyncSession,
    *,
    owner_user_id: str,
    status: ApprovalStatus | None,
    action_id: str | None,
    cursor: str | None,
    limit: int,
) -> list[tuple[Approval, Action]]:
    """Return one owner-scoped approval page with each proposed action."""
    statement = (
        select(Approval, Action)
        .join(Action, Action.id == Approval.action_id)
        .where(Approval.owner_user_id == owner_user_id)
    )
    if status is not None:
        statement = statement.where(Approval.status == status)
    if action_id is not None:
        statement = statement.where(Approval.action_id == action_id)
    statement = _apply_cursor(
        statement,
        timestamp_column=Approval.created_at,
        identifier_column=Approval.id,
        cursor=cursor,
    )
    statement = statement.order_by(
        Approval.created_at.desc(), Approval.id.desc()
    ).limit(limit + 1)
    rows = (await session.execute(statement)).all()
    return [(row[0], row[1]) for row in rows]


async def expire_due(session: AsyncSession, *, now: datetime) -> int:
    """Move every pending approval past its expiry to ``expired`` (FEAT-007).

    FEAT-007 expires a request exactly at ``Approval.expiresAt``. The lazy sweep
    runs before any approval read or decision, and the notification worker may
    also call it, so no scheduler is required for the state to be correct.
    """
    result = await session.execute(
        update(Approval)
        .where(
            Approval.status == ApprovalStatus.PENDING,
            Approval.expires_at <= now,
        )
        .values(status=ApprovalStatus.EXPIRED)
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0)


async def lapse_pending_for_threads(
    session: AsyncSession, *, thread_ids: Sequence[str]
) -> int:
    """Expire every pending approval on these threads inside the caller's unit of work.

    Revoking a friendship closes its threads and lapses any unanswered approval
    without executing its action (FEAT-003; schema.md Friendship). The Action row
    keeps its proposed state; only the Approval moves to expired so no decision
    can bind it, matching how a past-due approval lapses (FEAT-007).
    """
    if not thread_ids:
        return 0
    result = await session.execute(
        update(Approval)
        .where(
            Approval.status == ApprovalStatus.PENDING,
            Approval.action_id.in_(
                select(Action.id).where(Action.thread_id.in_(list(thread_ids)))
            ),
        )
        .values(status=ApprovalStatus.EXPIRED)
        .execution_options(synchronize_session=False)
    )
    return int(result.rowcount or 0)


async def pending_thread_ids(
    session: AsyncSession, thread_ids: Sequence[str], *, now: datetime
) -> set[str]:
    """Return the subset of threads with a live pending approval (C-001)."""
    if not thread_ids:
        return set()
    statement = (
        select(Action.thread_id)
        .join(Approval, Approval.action_id == Action.id)
        .where(
            Action.thread_id.in_(list(thread_ids)),
            Approval.status == ApprovalStatus.PENDING,
            Approval.expires_at > now,
        )
        .distinct()
    )
    return set((await session.scalars(statement)).all())


@dataclass(frozen=True, slots=True)
class PendingDecisionSummary:
    """One thread's pending decision, projected from summary columns only.

    C-001 revision 13 gives the conversation row the approval identifier and
    expiry plus the action's thread, description, category, cost, and — for a
    purchase — currency. The parameters payload, the versions, and the rest of
    the Action never load for this projection (FEAT-007, Screen 7).
    """

    approval_id: str
    thread_id: str
    description: str
    category: ActionClass
    cost_cents: int
    currency: str | None
    expires_at: datetime


async def pending_decisions(
    session: AsyncSession,
    thread_ids: Sequence[str],
    *,
    owner_user_id: str,
    now: datetime,
) -> list[PendingDecisionSummary]:
    """Return the live pending approvals on these threads, earliest first.

    The read is scoped in SQL to the owner, to approvals still pending, and to
    windows still open at ``now``; it selects the summary columns only. The
    ordering puts a thread's earliest-expiring approval first with the approval
    id breaking a tie, so the first row per thread is the decision its row shows
    (C-001 revision 13, FEAT-007, Screen 7).
    """
    if not thread_ids:
        return []
    statement = (
        select(
            Approval.id.label("approval_id"),
            Action.thread_id.label("thread_id"),
            Action.description.label("description"),
            Action.category.label("category"),
            Action.cost_cents.label("cost_cents"),
            # Read the purchase currency out of the payload without loading the
            # payload itself; no other category projects a currency (C-001
            # revision 13).
            case(
                (
                    Action.category == ActionClass.PURCHASE,
                    Action.parameters["currency"].as_string(),
                ),
                else_=None,
            ).label("currency"),
            Approval.expires_at.label("expires_at"),
        )
        .join(Action, Action.id == Approval.action_id)
        .where(
            Approval.owner_user_id == owner_user_id,
            Approval.status == ApprovalStatus.PENDING,
            Approval.expires_at > now,
            Action.thread_id.in_(list(thread_ids)),
        )
        .order_by(Action.thread_id, Approval.expires_at, Approval.id)
    )
    rows = (await session.execute(statement)).all()
    return [
        PendingDecisionSummary(
            approval_id=row.approval_id,
            thread_id=row.thread_id,
            description=row.description,
            category=row.category,
            cost_cents=row.cost_cents,
            currency=row.currency,
            expires_at=row.expires_at,
        )
        for row in rows
    ]


async def add_action(session: AsyncSession, **values: object) -> Action:
    action = Action(**values)
    session.add(action)
    await session.flush()
    return action


async def add_approval(session: AsyncSession, **values: object) -> Approval:
    approval = Approval(**values)
    session.add(approval)
    await session.flush()
    return approval
