"""Seed helpers and test doubles for the memory service.

The embedding client is replaced by a deterministic double so no test opens a
network connection. The vector index is the real SQLite adapter, so ranking and
removal are exercised against a working store rather than a stub.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select

from app.memory.embeddings import EmbeddingUnavailable
from app.persistence.database import Database
from app.persistence.models.conversations import Message, Thread
from app.persistence.models.enums import (
    DisclosureState,
    MemoryKind,
    MemoryStatus,
    MessageStatus,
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
from app.persistence.models.memory import ShadowMemory

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


class FakeEmbedder:
    """A deterministic C-004 embedding double."""

    def __init__(
        self,
        *,
        vectors: dict[str, list[float]] | None = None,
        default: list[float] | None = None,
        fail: bool = False,
    ) -> None:
        self.vectors = vectors or {}
        self.default = default or [1.0, 0.0, 0.0, 0.0]
        self.fail = fail
        self.calls: list[str] = []
        self.before: Callable[[str], Awaitable[None]] | None = None

    async def embed(self, text: str) -> list[float]:
        self.calls.append(text)
        if self.before is not None:
            await self.before(text)
        if self.fail:
            raise EmbeddingUnavailable("the test embedder is unavailable")
        return list(self.vectors.get(text, self.default))


async def create_owner(
    database: Database,
    *,
    display_name: str = "Dana Whitfield",
    model_version: str = "test-model",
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
        status=UserStatus.ACTIVE,
        created_at=NOW,
    )
    shadow = Shadow(
        id=str(uuid4()),
        user_id=user_id,
        name="Dana's shadow",
        tone=ShadowTone.PLAIN,
        status=ShadowStatus.ACTIVE,
        model_version=model_version,
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(user)
        session.add(shadow)
        await session.commit()
    return user


async def shadow_for(database: Database, user_id: str) -> Shadow:
    async with database.session() as session:
        shadow = await session.scalar(select(Shadow).where(Shadow.user_id == user_id))
    assert shadow is not None
    return shadow


async def create_thread(
    database: Database,
    *,
    kind: ThreadKind = ThreadKind.OWNER_SHADOW,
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
        await session.commit()
    return thread


async def create_message(database: Database, *, thread_id: str) -> Message:
    """Create one system message in a thread so a memory can name it as its source."""
    message = Message(
        id=str(uuid4()),
        thread_id=thread_id,
        sender_type=SenderType.SYSTEM,
        sender_user_id=None,
        sender_shadow_id=None,
        body="The owner shared a durable preference.",
        disclosure_label="System",
        status=MessageStatus.SENT,
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(message)
        await session.commit()
    return message


async def insert_memory(
    database: Database,
    *,
    shadow_id: str,
    kind: MemoryKind = MemoryKind.PREFERENCE,
    content: str = "I prefer morning meetings.",
    status: MemoryStatus = MemoryStatus.PROPOSED,
    confidence: float = 0.8,
    source_thread_id: str | None = None,
    source_message_id: str | None = None,
) -> dict[str, Any]:
    """Insert a row directly so lifecycle states can be arranged."""
    memory = ShadowMemory(
        id=str(uuid4()),
        shadow_id=shadow_id,
        kind=kind,
        content=content,
        source_thread_id=source_thread_id,
        source_message_id=source_message_id,
        confidence=confidence,
        status=status,
        created_at=NOW,
        updated_at=NOW,
    )
    async with database.session() as session:
        session.add(memory)
        await session.commit()
        return {
            "id": memory.id,
            "content": memory.content,
            "status": memory.status,
            "confidence": memory.confidence,
        }


async def read_memory(database: Database, memory_id: str):
    async with database.session() as session:
        return await session.scalar(select(ShadowMemory).where(ShadowMemory.id == memory_id))
