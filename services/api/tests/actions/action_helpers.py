"""Seed builders and the proposal helper for the action tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select, update

from app.actions.service import ActionProposalInput, ActionService, ProposalResult
from app.persistence.database import Database
from app.persistence.models.conversations import Thread, ThreadParticipant
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    DisclosureState,
    ParticipantRole,
    PolicyDecision,
    PolicyScopeType,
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
from app.persistence.models.identity import Shadow, User
from app.persistence.models.policy import PolicyRule
from app.policy.resolver import ResolutionScope

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


class MutableClock:
    """A clock the expiry tests advance without sleeping."""

    def __init__(self, now: datetime = NOW) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


async def create_user(
    database: Database,
    *,
    display_name: str = "Dana Whitfield",
    status: UserStatus = UserStatus.ACTIVE,
) -> User:
    user_id = str(uuid4())
    user = User(
        id=user_id,
        display_name=display_name,
        email=f"{user_id}@example.test",
        locale=UserLocale.EN_US,
        role=UserRole.USER,
        age_attested_at=None if status is UserStatus.PENDING else NOW,
        status=status,
        created_at=NOW,
    )
    shadow = Shadow(
        user_id=user_id,
        name=f"{display_name.split()[0]}'s shadow",
        tone=ShadowTone.PLAIN,
        status=ShadowStatus.ACTIVE,
        model_version="test-model",
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(user)
        session.add(shadow)
        await session.commit()
    return user


async def get_shadow(database: Database, user_id: str) -> Shadow:
    async with database.session() as session:
        shadow = await session.scalar(select(Shadow).where(Shadow.user_id == user_id))
    assert shadow is not None
    return shadow


async def create_thread(
    database: Database,
    *,
    owner_id: str,
    recipient_id: str | None = None,
    kind: ThreadKind = ThreadKind.SHADOW_SHADOW,
) -> Thread:
    participant_ids = [owner_id] if recipient_id is None else [owner_id, recipient_id]
    thread = Thread(
        id=str(uuid4()),
        kind=kind,
        status=ThreadStatus.ACTIVE,
        disclosure_state=DisclosureState.LABELED,
        created_at=NOW - timedelta(minutes=1),
        last_message_at=NOW,
    )
    async with database.session() as session:
        session.add(thread)
        for index, user_id in enumerate(participant_ids):
            session.add(
                ThreadParticipant(
                    id=str(uuid4()),
                    thread_id=thread.id,
                    user_id=user_id,
                    role=ParticipantRole.OWNER if index == 0 else ParticipantRole.RECIPIENT,
                    joined_at=NOW,
                )
            )
        await session.commit()
    return thread


async def set_rule(
    database: Database,
    *,
    owner_id: str,
    action_category: ActionCategory,
    decision: PolicyDecision,
    spend_limit_cents: int | None = None,
    approval_window_minutes: int | None = None,
    scope_type: PolicyScopeType = PolicyScopeType.GLOBAL,
    scope_id: str | None = None,
) -> PolicyRule:
    """Create or replace the matching rule so a test states the current policy."""
    async with database.session() as session:
        existing = await session.scalar(
            select(PolicyRule).where(
                PolicyRule.user_id == owner_id,
                PolicyRule.action_category == action_category,
                PolicyRule.scope_type == scope_type,
                PolicyRule.scope_id == scope_id,
            )
        )
        if existing is None:
            rule = PolicyRule(
                id=str(uuid4()),
                user_id=owner_id,
                scope_type=scope_type,
                scope_id=scope_id,
                action_category=action_category,
                decision=decision,
                spend_limit_cents=spend_limit_cents,
                quiet_start=None,
                quiet_end=None,
                approval_window_minutes=approval_window_minutes,
                created_at=NOW,
                updated_at=NOW,
            )
            session.add(rule)
        else:
            existing.decision = decision
            existing.spend_limit_cents = spend_limit_cents
            existing.approval_window_minutes = approval_window_minutes
            existing.updated_at = NOW
            rule = existing
        await session.commit()
    return rule


async def propose(
    service: ActionService,
    database: Database,
    *,
    owner: User,
    thread: Thread,
    category: ActionClass = ActionClass.SCHEDULING,
    target_service: TargetService = TargetService.CALENDAR,
    description: str = "Book a table for two on Thursday at seven.",
    risk_level: RiskLevel = RiskLevel.LOW,
    reversible: bool = True,
    cost_cents: int = 0,
    scope: ResolutionScope | None = None,
    idempotency_key: str | None = None,
) -> ProposalResult:
    shadow = await get_shadow(database, owner.id)
    return await service.propose(
        ActionProposalInput(
            thread_id=thread.id,
            owner_user_id=owner.id,
            actor_shadow_id=shadow.id,
            category=category,
            target_service=target_service,
            description=description,
            risk_level=risk_level,
            reversible=reversible,
            cost_cents=cost_cents,
            scope=scope,
            idempotency_key=idempotency_key,
        )
    )


async def mark_rule_updated(database: Database, user_id: str) -> None:
    """Bump every rule's update stamp without changing its decision."""
    async with database.session() as session:
        await session.execute(
            update(PolicyRule)
            .where(PolicyRule.user_id == user_id)
            .values(updated_at=NOW + timedelta(minutes=1))
        )
        await session.commit()
