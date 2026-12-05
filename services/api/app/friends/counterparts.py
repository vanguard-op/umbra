"""Counterpart reads through the identity service (C-001; FEAT-003).

The friend graph never reads the account table. A counterpart is whatever the
identity service says about that account, projected to the ``UserSummary`` shape
C-001 returns for a friendship or invitation.
"""

from __future__ import annotations

from typing import Protocol

from app.errors import ProblemException
from app.friends.schemas import UserSummary
from app.identity.service import IdentityService


class CounterpartDirectory(Protocol):
    """The account projection the friend graph needs, owned by the identity module."""

    async def get(self, user_id: str) -> UserSummary | None: ...

    async def get_many(self, user_ids: set[str]) -> dict[str, UserSummary]: ...


class IdentityCounterparts:
    """Project accounts the identity service exposes into counterpart summaries."""

    def __init__(self, identity: IdentityService) -> None:
        self._identity = identity

    async def get(self, user_id: str) -> UserSummary | None:
        """Return the counterpart summary, or ``None`` when the account is closed."""
        try:
            user = await self._identity.get_me(user_id=user_id)
        except ProblemException as exc:
            if exc.status not in (401, 403):
                raise
            # The identity service reports a missing, suspended, or deleted account
            # as unavailable; the friend graph treats it as a closed contact.
            return None
        return UserSummary(
            id=user.id,
            displayName=user.display_name,
            photoUrl=user.photo_url,
        )

    async def get_many(self, user_ids: set[str]) -> dict[str, UserSummary]:
        """Return every summary the identity service still exposes for the set."""
        summaries: dict[str, UserSummary] = {}
        for user_id in user_ids:
            summary = await self.get(user_id)
            if summary is not None:
                summaries[summary.id] = summary
        return summaries
