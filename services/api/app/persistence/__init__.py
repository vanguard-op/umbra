"""Async persistence: engine, session factory, unit of work, and schema spine.

Importing this package registers the Phase 1 entity metadata on ``Base`` so both
Alembic and the application see the same schema.
"""

from __future__ import annotations

from app.persistence.base import Base
from app.persistence.database import Database
from app.persistence.models import (
    Action,
    Approval,
    AuditEvent,
    Block,
    Connection,
    FriendGroup,
    FriendGroupMember,
    Friendship,
    Invite,
    Message,
    NotificationPreference,
    PolicyRule,
    Report,
    Shadow,
    ShadowMemory,
    Thread,
    ThreadParticipant,
    User,
)
from app.persistence.unit_of_work import UnitOfWork

__all__ = [
    "Action",
    "Approval",
    "AuditEvent",
    "Base",
    "Block",
    "Connection",
    "Database",
    "FriendGroup",
    "FriendGroupMember",
    "Friendship",
    "Invite",
    "Message",
    "NotificationPreference",
    "PolicyRule",
    "Report",
    "Shadow",
    "ShadowMemory",
    "Thread",
    "ThreadParticipant",
    "UnitOfWork",
    "User",
]
