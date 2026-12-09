"""The Phase 1 schema spine.

Importing this package registers every entity table on ``Base.metadata``, which
is what Alembic autogenerate compares against. Domain modules import their
entities from here rather than declaring a second mapping of the same table.
"""

from __future__ import annotations

from app.persistence.models.actions import Action, Approval
from app.persistence.models.audit import AuditEvent
from app.persistence.models.connections import Connection
from app.persistence.models.conversations import (
    Message,
    MessageHold,
    Thread,
    ThreadParticipant,
    ThreadProposal,
)
from app.persistence.models.identity import PasskeyCredential, Shadow, User
from app.persistence.models.memory import ShadowMemory
from app.persistence.models.notifications import Digest, DigestItem, NotificationPreference
from app.persistence.models.policy import PolicyRule
from app.persistence.models.safety import Report
from app.persistence.models.social import (
    Block,
    FriendGroup,
    FriendGroupMember,
    Friendship,
    FriendshipVoice,
    Invite,
)

__all__ = [
    "Action",
    "Approval",
    "AuditEvent",
    "Block",
    "Connection",
    "Digest",
    "DigestItem",
    "FriendGroup",
    "FriendGroupMember",
    "Friendship",
    "FriendshipVoice",
    "Invite",
    "Message",
    "MessageHold",
    "NotificationPreference",
    "PasskeyCredential",
    "PolicyRule",
    "Report",
    "Shadow",
    "ShadowMemory",
    "Thread",
    "ThreadParticipant",
    "ThreadProposal",
    "User",
]
