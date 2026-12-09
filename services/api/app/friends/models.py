"""ORM models owned by the friend graph (``docs/Umbra/schema.md``; C-001).

The Phase 1 schema spine maps Friendship, FriendshipVoice, Invite, FriendGroup,
FriendGroupMember, and Block in ``app.persistence.models.social``. Importing the names here keeps
the module's repository pointed at one mapping instead of declaring a second one.
"""

from __future__ import annotations

from app.persistence.models.social import (
    Block,
    FriendGroup,
    FriendGroupMember,
    Friendship,
    FriendshipVoice,
    Invite,
)

__all__ = [
    "Block",
    "FriendGroup",
    "FriendGroupMember",
    "Friendship",
    "FriendshipVoice",
    "Invite",
]
