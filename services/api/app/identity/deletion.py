"""Account-deletion transitions that cross module boundaries (FEAT-015, NFR-031).

The identity module owns the account row but not its conversations or approvals.
When the owner requests deletion, every open thread closes with one close time and
every pending approval lapses without executing; both writes must join the
identity request's unit of work so a failed deletion leaves the account and its
threads untouched (C-001 revision 20, Screens 24).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.actions.service import lapse_pending_approvals_for_threads
from app.conversations.service import (
    close_open_threads_for_user,
    delete_messages_sent_by,
    list_thread_ids_for_user,
)
from app.identity.repository import SqlUserStore
from app.persistence.models.identity import Shadow, User


class SqlAccountRecords:
    """Write an account's deletion transitions on the caller's session.

    The request path closes threads and lapses approvals; the removal path, once
    the window has passed, takes the account's messages and row so the address
    can start again with no history.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def close(self, *, user_id: str, at: datetime) -> None:
        """Write the deletion transitions inside the identity transaction."""
        thread_ids = await list_thread_ids_for_user(self._session, user_id=user_id)
        await close_open_threads_for_user(
            self._session, user_id=user_id, closed_at=at
        )
        # Lapse every pending approval on any thread the account participates in,
        # including one whose thread closed earlier while its approval stayed
        # pending; the Action row stays proposed and never executes.
        await lapse_pending_approvals_for_threads(
            self._session, thread_ids=thread_ids
        )

    async def remove(self, *, user: User) -> None:
        """Remove the account's messages and row once the window has passed.

        The sender columns are constrained to match the sender type, so the
        account's own messages go with it rather than leaving rows whose sender
        vanished; the counterpart's messages and every pseudonymous report stay
        (FEAT-001, FEAT-015, NFR-031, NFR-036). The database cascades the rest.
        """
        shadow_id = await self._session.scalar(
            select(Shadow.id).where(Shadow.user_id == user.id)
        )
        await delete_messages_sent_by(
            self._session, user_id=user.id, shadow_id=shadow_id
        )
        await SqlUserStore(self._session).delete(user)


__all__ = ["SqlAccountRecords"]
