"""Staff second-factor sign-in and the role-scoped admin session (C-002; NFR-013).

A challenge is issued with the same response shape whether or not the address
belongs to a staff account. Only an active staff account receives a one-time
code, and a staff session is issued only after that code is verified and the
account's role is re-checked. Refresh credentials are namespaced to the admin
surface, so an owner session can never be upgraded to a staff session by calling
the admin refresh operation.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime

from app.admin.repository import AdminUserRepository
from app.admin.schemas import AdminChallenge
from app.admin.tokens import (
    ADMIN_CODE_NAMESPACE,
    ADMIN_CODE_PURPOSE,
    AdminChallengeStore,
    AdminRefreshStore,
)
from app.errors import ProblemException
from app.gateway.principal import Principal, SessionStore, is_staff_role
from app.identity.email import EmailSender
from app.identity.schemas import Session, UserRead
from app.identity.tokens import EmailCodeStore
from app.persistence.database import Database
from app.persistence.models.enums import UserStatus
from app.persistence.models.identity import User

logger = logging.getLogger("app.admin.auth")

_ACCESS_DENIED = "Access denied."


def code_identity(email: str) -> str:
    """Namespace an address so an owner code cannot satisfy a staff check.

    The namespace contains spaces, which no account address can contain, so a
    staff code key can never collide with an owner code key for a crafted
    address.
    """
    return f"{ADMIN_CODE_NAMESPACE} {email.strip().lower()}"


class AdminAuthService:
    """Challenge, session, refresh, and sign-out rules for the staff console."""

    def __init__(
        self,
        *,
        database: Database,
        challenges: AdminChallengeStore,
        email_codes: EmailCodeStore,
        refresh_tokens: AdminRefreshStore,
        sessions: SessionStore,
        email_sender: EmailSender | None,
        access_token_ttl_seconds: int,
        email_code_ttl_seconds: int,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._database = database
        self._challenges = challenges
        self._email_codes = email_codes
        self._refresh_tokens = refresh_tokens
        self._sessions = sessions
        self._email_sender = email_sender
        self._access_ttl = access_token_ttl_seconds
        self._email_code_ttl = email_code_ttl_seconds
        self._clock = clock or (lambda: datetime.now(UTC))

    async def create_challenge(self, *, email: str) -> AdminChallenge:
        """Issue a challenge and, for an active staff account, send its code."""
        sender = self._email_sender
        if sender is None:
            raise ProblemException(status=503, detail="Email delivery is unavailable right now.")

        challenge_id, expires_at = await self._challenges.issue(email)
        user = await self._user_by_email(email)
        if user is None or not is_staff_role(user.role) or user.status is not UserStatus.ACTIVE:
            return AdminChallenge(challenge_id=challenge_id, expires_at=expires_at)

        code = await self._email_codes.issue(code_identity(email), ADMIN_CODE_PURPOSE)
        minutes = max(self._email_code_ttl // 60, 1)
        try:
            await sender.send_login_code(email, code, minutes=minutes)
        except OSError as exc:
            logger.warning("staff code delivery failed", extra={"errorType": type(exc).__name__})
            raise ProblemException(
                status=503, detail="Email delivery is unavailable right now."
            ) from exc
        return AdminChallenge(challenge_id=challenge_id, expires_at=expires_at)

    async def create_session(self, *, challenge_id: str, code: str) -> Session:
        """Verify the second factor and issue a second-factor staff session."""
        email = await self._challenges.get(challenge_id)
        if email is None:
            raise ProblemException(status=401, detail=_ACCESS_DENIED)

        purpose = await self._email_codes.consume(code_identity(email), code)
        if purpose != ADMIN_CODE_PURPOSE:
            raise ProblemException(status=401, detail=_ACCESS_DENIED)

        user = await self._user_by_email(email)
        if (
            user is None
            or not is_staff_role(user.role)
            or user.status is not UserStatus.ACTIVE
        ):
            raise ProblemException(status=401, detail=_ACCESS_DENIED)

        await self._challenges.consume(challenge_id)
        return await self._issue_session(user)

    async def refresh(self, *, refresh_token: str) -> Session:
        """Rotate a staff refresh credential and re-check the current role."""
        record = await self._refresh_tokens.rotate(refresh_token)
        if record is None:
            raise ProblemException(status=401, detail=_ACCESS_DENIED)
        user = await self._user_by_id(record.user_id)
        if (
            user is None
            or not is_staff_role(user.role)
            or user.status is not UserStatus.ACTIVE
        ):
            raise ProblemException(status=401, detail=_ACCESS_DENIED)
        return await self._issue_session(user)

    async def sign_out(self, *, access_token: str, principal: Principal) -> None:
        """Revoke the staff access session and its refresh credential."""
        await self._refresh_tokens.revoke_for_session(principal.sessionId)
        await self._sessions.revoke(access_token)

    async def _issue_session(self, user: User) -> Session:
        access_token, principal = await self._sessions.create(
            user_id=user.id,
            role=user.role,
            second_factor=True,
        )
        refresh_token, _ = await self._refresh_tokens.issue(
            user_id=user.id, session_id=principal.sessionId
        )
        return Session(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="Bearer",
            expires_in=self._access_ttl,
            user=UserRead.model_validate(user),
        )

    async def _user_by_email(self, email: str) -> User | None:
        async with self._database.session() as session:
            return await AdminUserRepository(session).by_email(email)

    async def _user_by_id(self, user_id: str) -> User | None:
        async with self._database.session() as session:
            return await AdminUserRepository(session).by_id(user_id)


__all__ = ["AdminAuthService", "code_identity"]
