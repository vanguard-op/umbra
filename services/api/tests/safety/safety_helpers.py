"""Seed helpers and the fake C-004 classifier for the safety tests."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from app.persistence.database import Database
from app.persistence.models.conversations import Message, Thread, ThreadParticipant
from app.persistence.models.enums import (
    DisclosureState,
    MessageStatus,
    ParticipantRole,
    SenderType,
    ShadowStatus,
    ShadowTone,
    ThreadKind,
    ThreadStatus,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.persistence.models.identity import Shadow, User
from app.safety.classifier import Classification
from app.safety.schemas import ParticipantAgeStatus, RiskCategory, SafetyDirection

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


class FakeClassifier:
    """A programmable C-004 classification double that records every call."""

    def __init__(
        self,
        *,
        label: RiskCategory = RiskCategory.NONE,
        score: float = 0.0,
        error: Exception | None = None,
    ) -> None:
        self.label = label
        self.score = score
        self.error = error
        self.calls: list[dict[str, object]] = []

    async def classify(
        self,
        *,
        body: str,
        sender_type: SenderType,
        direction: SafetyDirection,
        participant_age_status: ParticipantAgeStatus,
    ) -> Classification:
        self.calls.append(
            {
                "body": body,
                "senderType": sender_type,
                "direction": direction,
                "participantAgeStatus": participant_age_status,
            }
        )
        if self.error is not None:
            raise self.error
        return Classification(label=self.label, score=self.score)


async def create_user(
    database: Database,
    *,
    display_name: str = "Dana Whitfield",
    status: UserStatus = UserStatus.ACTIVE,
) -> User:
    """Create an account and the shadow every owner receives."""
    user_id = str(uuid4())
    user = User(
        id=user_id,
        display_name=display_name,
        email=f"{user_id}@example.test",
        locale=UserLocale.EN_US,
        role=UserRole.USER,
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
                    role=ParticipantRole.OWNER if index == 0 else ParticipantRole.RECIPIENT,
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
) -> Message:
    message = Message(
        id=str(uuid4()),
        thread_id=thread_id,
        sender_type=sender_type,
        sender_user_id=sender_user_id,
        sender_shadow_id=sender_shadow_id,
        body=body,
        disclosure_label=disclosure_label,
        status=MessageStatus.DELIVERED,
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(message)
        thread = await session.get(Thread, thread_id)
        assert thread is not None
        thread.last_message_at = NOW
        await session.commit()
    return message


def check_body(
    *,
    thread_id: str,
    body: str = "Are you okay?",
    sender_type: str = "shadow",
    direction: str = "outgoing",
    participant_age_status: str = "adult",
) -> dict[str, str]:
    return {
        "threadId": thread_id,
        "senderType": sender_type,
        "direction": direction,
        "body": body,
        "participantAgeStatus": participant_age_status,
    }
