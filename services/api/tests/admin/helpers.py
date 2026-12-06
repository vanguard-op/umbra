"""Seed helpers for the admin safety-slice tests."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select

from app.persistence.database import Database
from app.persistence.models.actions import Action
from app.persistence.models.conversations import (
    Message,
    MessageHold,
    Thread,
    ThreadParticipant,
)
from app.persistence.models.enums import (
    ActionClass,
    ActionStatus,
    DisclosureState,
    FriendshipStatus,
    MessageHoldCategory,
    MessageHoldStatus,
    MessageStatus,
    ParticipantRole,
    ReportCategory,
    ReportSource,
    ReportStatus,
    RiskLevel,
    SenderType,
    ShadowConsent,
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
from app.persistence.models.safety import Report
from app.persistence.models.social import Friendship

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


async def create_user(
    database: Database,
    *,
    display_name: str = "Dana Whitfield",
    email: str | None = None,
    role: UserRole = UserRole.USER,
    status: UserStatus = UserStatus.ACTIVE,
) -> User:
    """Create an account and the shadow every owner receives."""
    user_id = str(uuid4())
    user = User(
        id=user_id,
        display_name=display_name,
        email=email or f"{user_id}@example.test",
        locale=UserLocale.EN_US,
        role=role,
        age_attested_at=NOW,
        status=status,
        created_at=NOW,
    )
    shadow = Shadow(
        id=str(uuid4()),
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
        result = await session.scalars(
            select(Shadow).where(Shadow.user_id == user_id)
        )
        shadow = result.one_or_none()
    assert shadow is not None
    return shadow


async def create_thread(
    database: Database,
    *,
    kind: ThreadKind = ThreadKind.SHADOW_SHADOW,
    participant_ids: list[str],
) -> Thread:
    thread = Thread(
        id=str(uuid4()),
        kind=kind,
        status=ThreadStatus.ACTIVE,
        disclosure_state=DisclosureState.LABELED,
        created_at=NOW,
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
                    role=(
                        ParticipantRole.OWNER
                        if index == 0
                        else ParticipantRole.RECIPIENT
                    ),
                    joined_at=NOW,
                )
            )
        await session.commit()
    return thread


async def add_message(
    database: Database,
    *,
    thread_id: str,
    sender_type: SenderType,
    body: str,
    sender_user_id: str | None = None,
    sender_shadow_id: str | None = None,
    disclosure_label: str = "",
    status: MessageStatus = MessageStatus.DELIVERED,
    created_at: datetime = NOW,
) -> Message:
    message = Message(
        id=str(uuid4()),
        thread_id=thread_id,
        sender_type=sender_type,
        sender_user_id=sender_user_id,
        sender_shadow_id=sender_shadow_id,
        body=body,
        disclosure_label=disclosure_label,
        status=status,
        created_at=created_at,
    )
    async with database.session() as session:
        session.add(message)
        thread = await session.get(Thread, thread_id)
        assert thread is not None
        thread.last_message_at = created_at
        await session.commit()
    return message


async def create_friendship(
    database: Database, *, requester_id: str, addressee_id: str
) -> Friendship:
    friendship = Friendship(
        id=str(uuid4()),
        requester_id=requester_id,
        addressee_id=addressee_id,
        status=FriendshipStatus.ACCEPTED,
        shadow_consent=ShadowConsent.PERSISTENT,
        created_at=NOW,
        responded_at=NOW,
    )
    async with database.session() as session:
        session.add(friendship)
        await session.commit()
    return friendship


async def create_action(
    database: Database,
    *,
    thread_id: str,
    owner_user_id: str,
    actor_shadow_id: str,
    description: str = "Email the venue about the seating plan.",
    status: ActionStatus = ActionStatus.PROPOSED,
) -> Action:
    action = Action(
        id=str(uuid4()),
        thread_id=thread_id,
        actor_shadow_id=actor_shadow_id,
        owner_user_id=owner_user_id,
        category=ActionClass.MESSAGING,
        target_service=TargetService.EMAIL,
        description=description,
        risk_level=RiskLevel.LOW,
        status=status,
        reversible=True,
        cost_cents=0,
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(action)
        await session.commit()
    return action


async def create_hold(
    database: Database,
    *,
    message_id: str,
    category: MessageHoldCategory = MessageHoldCategory.SELF_HARM,
    severity: float | None = 0.91,
    reason: str = "The message was classified above the delivery threshold.",
    status: MessageHoldStatus = MessageHoldStatus.HELD,
) -> MessageHold:
    hold = MessageHold(
        id=str(uuid4()),
        message_id=message_id,
        category=category,
        severity=severity,
        reason=reason,
        status=status,
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(hold)
        await session.commit()
    return hold


async def create_report(
    database: Database,
    *,
    reporter_user_id: str | None,
    reporter_ref: str | None = None,
    source: ReportSource = ReportSource.USER,
    hold_id: str | None = None,
    thread_id: str | None = None,
    message_id: str | None = None,
    category: ReportCategory = ReportCategory.HARASSMENT,
    status: ReportStatus = ReportStatus.OPEN,
    detail: str = "The agent kept pressuring me after I asked it to stop.",
    created_at: datetime = NOW,
    resolved_at: datetime | None = None,
) -> Report:
    report = Report(
        id=str(uuid4()),
        reporter_user_id=reporter_user_id,
        reporter_ref=reporter_ref,
        source=source,
        hold_id=hold_id,
        thread_id=thread_id,
        message_id=message_id,
        category=category,
        detail=detail,
        status=status,
        created_at=created_at,
        resolved_at=resolved_at,
    )
    async with database.session() as session:
        session.add(report)
        await session.commit()
    return report
