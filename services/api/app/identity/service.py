"""Account lifecycle and session rules (FEAT-001, NFR-013, NFR-019, NFR-038).

The service owns one transaction per operation: it opens no second unit of work,
commits once after the writes it made, and leaves rollback to the request session.
Authentication decisions are made here, never in a router: the age floor, the
duplicate-address resume, the passkey or one-time-code proof, the owner-scoped
profile edits, and the photo rules all live in this module.
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Protocol
from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import AuditEntry, record, record_suspension
from app.errors import ProblemException
from app.gateway.principal import Principal, SessionStore
from app.identity.email import EmailSender
from app.identity.events import (
    EVENT_ACCOUNT_CREATED,
    EVENT_AGE_ATTESTED,
    EVENT_PROFILE_COMPLETED,
    EVENT_SHADOW_CREATED,
    AnalyticsEmitter,
)
from app.identity.models import DEFAULT_TIME_ZONE, User
from app.identity.pagination import decode_cursor, encode_cursor
from app.identity.passkeys import (
    AssertionResult,
    Challenge,
    PasskeyError,
    PasskeyService,
    VerifiedCredential,
)
from app.identity.repository import IdentityStores, SqlUserStore, new_user
from app.identity.schemas import (
    AgeAttestation,
    PasskeyCredentialPage,
    PasskeyCredentialView,
    Session,
    UserRead,
)
from app.identity.storage import PhotoStore, PhotoStoreError
from app.identity.tokens import AttestationStore, EmailCodeStore, RefreshTokenStore
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActorRole,
    AuditTargetType,
    ShadowTone,
    UserLocale,
    UserStatus,
)
from app.policy.service import PolicyService
from app.shadows.service import ShadowService

logger = logging.getLogger("app.identity")

DEFAULT_DISPLAY_NAME = "New owner"
MAX_PHOTO_BYTES = 5 * 1024 * 1024
# NFR-031: a deletion request records when its 30-day removal window closes.
DELETION_WINDOW = timedelta(days=30)

_IMAGE_TYPES = {
    "jpg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}
_UNSUPPORTED_PHOTO = "Choose a JPEG, PNG, or WebP image up to 5 MB."

# FEAT-011: an automated safety detection is a system actor; only the Trust and
# Safety roles may also suspend an account (C-002 authorization).
SYSTEM_ACTOR_ID = "system"
MINOR_DETECTION_REASON = "A safety check detected the participant is below 18."
MINOR_ESCALATION_ACTION = "escalate_minor_case"
MINOR_ESCALATION_REASON = "The under-18 case was escalated to the Trust and Safety Lead."
_SUSPENSION_ROLES = frozenset(
    {ActorRole.SYSTEM, ActorRole.TRUST_SAFETY, ActorRole.TRUST_SAFETY_LEAD}
)


class SuspensionOutcome(StrEnum):
    """What the identity operation did for one detected under-18 participant."""

    SUSPENDED = "suspended"
    ALREADY_SUSPENDED = "already_suspended"
    NOT_FOUND = "not_found"
    DELETED = "deleted"


class AccountRecords(Protocol):
    """The conversation and action transitions an accepted deletion performs."""

    async def close(self, *, user_id: str, at: datetime) -> None:
        """Close every open thread and lapse every pending approval in the caller's unit of work."""
        ...

    async def remove(self, *, user: User) -> None:
        """Remove the account's messages and row once its removal window has passed."""
        ...


class SuspensionAudit(Protocol):
    """The two append-only entries a minor detection writes in its transaction."""

    async def record_suspension(
        self, *, actor_id: str, actor_role: ActorRole, target_id: str, reason: str
    ) -> None: ...

    async def record_escalation(
        self,
        *,
        actor_id: str,
        actor_role: ActorRole,
        target_id: str,
        thread_id: str | None,
        reason: str,
    ) -> None: ...


class SqlSuspensionAudit:
    """Write the suspension and escalation through the audit module's only path."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def record_suspension(
        self, *, actor_id: str, actor_role: ActorRole, target_id: str, reason: str
    ) -> None:
        await record_suspension(
            self._session,
            actor_id=actor_id,
            actor_role=actor_role,
            target_type=AuditTargetType.USER,
            target_id=target_id,
            reason=reason,
        )

    async def record_escalation(
        self,
        *,
        actor_id: str,
        actor_role: ActorRole,
        target_id: str,
        thread_id: str | None,
        reason: str,
    ) -> None:
        # The schema has no system-filed case entity, so the escalation is the
        # append-only audit entry tied to the thread where the signal was seen.
        target_type = AuditTargetType.THREAD if thread_id is not None else AuditTargetType.USER
        await record(
            self._session,
            AuditEntry(
                actor_id=actor_id,
                actor_role=actor_role,
                action=MINOR_ESCALATION_ACTION,
                target_type=target_type,
                target_id=thread_id or target_id,
                reason=reason,
            ),
        )


class AccountSuspensionService:
    """Suspend an account for a confirmed under-18 detection (FEAT-011).

    The operation is role-scoped, idempotent, and audited in the same unit of
    work as the account change. A repeated detection observes the suspended
    state and writes nothing, so a case is escalated exactly once. An audit
    failure rolls the account change back and propagates: the caller must fail
    closed rather than report a suspension that did not happen.
    """

    def __init__(
        self,
        *,
        database: Database,
        audit_factory: Callable[[AsyncSession], SuspensionAudit] | None = None,
    ) -> None:
        self._database = database
        self._audit_factory = audit_factory or SqlSuspensionAudit

    async def suspend_for_detected_minor(
        self,
        *,
        user_id: str,
        thread_id: str | None = None,
        actor_id: str = SYSTEM_ACTOR_ID,
        actor_role: ActorRole = ActorRole.SYSTEM,
        reason: str = MINOR_DETECTION_REASON,
    ) -> SuspensionOutcome:
        """Suspend one detected minor and record the escalation exactly once."""
        if actor_role not in _SUSPENSION_ROLES:
            raise ProblemException(
                status=403,
                detail="This role cannot suspend an account.",
            )
        async with self._database.unit_of_work() as unit:
            user = await SqlUserStore(unit.session).get_by_id(user_id)
            if user is None:
                return SuspensionOutcome.NOT_FOUND
            if user.status is UserStatus.DELETED:
                return SuspensionOutcome.DELETED
            if user.status is UserStatus.SUSPENDED:
                return SuspensionOutcome.ALREADY_SUSPENDED
            user.status = UserStatus.SUSPENDED
            audit = self._audit_factory(unit.session)
            await audit.record_suspension(
                actor_id=actor_id,
                actor_role=actor_role,
                target_id=user.id,
                reason=reason,
            )
            await audit.record_escalation(
                actor_id=actor_id,
                actor_role=actor_role,
                target_id=user.id,
                thread_id=thread_id,
                reason=MINOR_ESCALATION_REASON,
            )
            return SuspensionOutcome.SUSPENDED


def detect_image(data: bytes) -> tuple[str, str] | None:
    """Return the canonical extension and media type from the file signature."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", "image/webp"
    return None


class IdentityService:
    """Account creation, authentication, profile, and photo operations."""

    def __init__(
        self,
        *,
        stores: IdentityStores,
        shadows: ShadowService,
        policy: PolicyService,
        passkeys: PasskeyService,
        attestations: AttestationStore,
        email_codes: EmailCodeStore,
        refresh_tokens: RefreshTokenStore,
        sessions: SessionStore,
        analytics: AnalyticsEmitter,
        email_sender: EmailSender | None,
        photos: PhotoStore | None,
        commit: Callable[[], Awaitable[None]],
        access_token_ttl_seconds: int,
        email_code_ttl_seconds: int,
        account_records: AccountRecords | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._stores = stores
        self._shadows = shadows
        self._policy = policy
        self._passkeys = passkeys
        self._attestations = attestations
        self._email_codes = email_codes
        self._refresh_tokens = refresh_tokens
        self._sessions = sessions
        self._analytics = analytics
        self._email_sender = email_sender
        self._photos = photos
        self._commit = commit
        self._access_ttl = access_token_ttl_seconds
        self._email_code_ttl = email_code_ttl_seconds
        self._account_records = account_records
        self._clock = clock or (lambda: datetime.now(UTC))

    # -- Age attestation ---------------------------------------------------

    async def create_age_attestation(
        self, *, is_adult: bool, principal: Principal | None = None
    ) -> AgeAttestation:
        if not is_adult:
            raise ProblemException(
                status=403,
                detail="Umbra is for adults 18 and older, so we cannot create an account.",
            )
        if principal is not None:
            # A pending account completes its attestation from Age Attestation
            # and becomes active in the same session (FEAT-001, Screen 2).
            user = await self._load_owner(principal.userId)
            await self._record_attestation(user, session_id=principal.sessionId)
        token, expires_at = await self._attestations.issue()
        return AgeAttestation(attestation_token=token, expires_at=expires_at)

    # -- Passkey registration and sign-in ----------------------------------

    async def registration_options(self, *, email: str) -> Challenge:
        return await self._passkeys.registration_options(email)

    async def register(
        self,
        *,
        email: str,
        attestation_token: str | None,
        challenge_id: str,
        credential: dict,
        time_zone: str | None = None,
    ) -> Session:
        existing = await self._stores.users.get_by_email(email)
        await self._prepare_registration_address(existing)
        # C-001 revision 4, FEAT-001 path C: a registration without an
        # attestation starts pending instead of failing; a supplied token that
        # cannot be recorded is still rejected so an expired proof never passes.
        if attestation_token is not None and not await self._attestations.consume(
            attestation_token
        ):
            raise ProblemException(
                status=400,
                detail="The age attestation is missing or has expired. Confirm your age again.",
            )
        try:
            verified = await self._passkeys.verify_registration(
                email=email, challenge_id=challenge_id, credential=credential
            )
        except PasskeyError as exc:
            raise ProblemException(status=400, detail=str(exc)) from exc
        return await self._create_account(
            email=email,
            tone=ShadowTone.PLAIN,
            credential=verified,
            time_zone=time_zone,
            attested=attestation_token is not None,
        )

    async def sign_in_options(self, *, email: str) -> Challenge:
        return await self._passkeys.sign_in_options(email)

    async def create_session(self, *, challenge_id: str, credential: dict) -> Session:
        try:
            assertion: AssertionResult = await self._passkeys.verify_assertion(
                challenge_id=challenge_id, credential=credential
            )
        except PasskeyError as exc:
            raise ProblemException(status=401, detail=str(exc)) from exc
        user = await self._stores.users.get_by_id(assertion.user_id)
        if user is None or user.status in {UserStatus.SUSPENDED, UserStatus.DELETED}:
            raise ProblemException(status=401, detail="The passkey sign-in was rejected.")
        # Persist the advanced counter and last-used time with the accepted sign-in.
        await self._commit()
        issued = await self._issue_session(user)
        return issued.session

    # -- One-time email codes ----------------------------------------------

    async def send_email_code(self, *, email: str, purpose: str) -> None:
        code = await self._email_codes.issue(email, purpose)
        sender = self._email_sender
        if sender is None:
            raise ProblemException(status=503, detail="Email delivery is unavailable right now.")
        minutes = max(self._email_code_ttl // 60, 1)
        try:
            if purpose == "registration":
                await sender.send_registration_code(email, code, minutes=minutes)
            else:
                await sender.send_login_code(email, code, minutes=minutes)
        except OSError as exc:
            logger.warning("one-time code delivery failed", extra={"errorType": type(exc).__name__})
            raise ProblemException(
                status=503, detail="Email delivery is unavailable right now."
            ) from exc

    async def create_email_code_session(
        self, *, email: str, code: str, attestation_token: str | None
    ) -> Session:
        existing = await self._stores.users.get_by_email(email)
        purpose = await self._email_codes.consume(email, code)

        if purpose is None:
            raise ProblemException(status=401, detail="The code is incorrect or has expired.")
        if purpose == "registration":
            await self._prepare_registration_address(existing)
            # C-001 revision 4: the email-code registration follows the same
            # pending fallback as the passkey path (FEAT-001 path C).
            if attestation_token is not None and not await self._attestations.consume(
                attestation_token
            ):
                raise ProblemException(
                    status=400,
                    detail="The age attestation is missing or has expired. Confirm your age again.",
                )
            return await self._create_account(
                email=email,
                tone=ShadowTone.PLAIN,
                credential=None,
                attested=attestation_token is not None,
            )

        if existing is None:
            raise ProblemException(status=401, detail="The code is incorrect or has expired.")
        if existing.status in {UserStatus.SUSPENDED, UserStatus.DELETED}:
            raise ProblemException(status=401, detail="The code is incorrect or has expired.")
        issued = await self._issue_session(existing)
        return issued.session

    # -- Session refresh and sign-out --------------------------------------

    async def refresh(self, *, refresh_token: str) -> Session:
        record = await self._refresh_tokens.rotate(refresh_token)
        if record is None:
            raise ProblemException(status=401, detail="The refresh token is no longer valid.")
        user = await self._stores.users.get_by_id(record.user_id)
        if user is None or user.status in {UserStatus.SUSPENDED, UserStatus.DELETED}:
            raise ProblemException(status=401, detail="The refresh token is no longer valid.")
        issued = await self._issue_session(user)
        return issued.session

    async def sign_out(self, *, access_token: str, principal: Principal) -> None:
        await self._refresh_tokens.revoke_for_session(principal.sessionId)
        await self._sessions.revoke(access_token)

    # -- Registered devices ------------------------------------------------

    async def list_passkeys(
        self, *, user_id: str, cursor: str | None, limit: int
    ) -> PasskeyCredentialPage:
        """Return the owner's registered passkeys without any credential secret."""
        await self._load_owner(user_id)
        if cursor is not None:
            try:
                decode_cursor(cursor)
            except ValueError as exc:
                raise ProblemException(
                    status=400, detail="The cursor is not valid."
                ) from exc
        rows = await self._stores.passkeys.list_for_user(
            user_id, cursor=cursor, limit=limit
        )
        has_more = len(rows) > limit
        page_rows = rows[:limit]
        next_cursor = None
        if has_more and page_rows:
            last = page_rows[-1]
            next_cursor = encode_cursor(last.created_at, last.id)
        return PasskeyCredentialPage(
            items=[PasskeyCredentialView.model_validate(row) for row in page_rows],
            next_cursor=next_cursor,
        )

    async def remove_passkey(self, *, user_id: str, passkey_id: str) -> None:
        """Revoke one credential the caller owns (FEAT-001, NFR-013)."""
        await self._load_owner(user_id)
        removed = await self._stores.passkeys.delete_owned(user_id, passkey_id)
        if not removed:
            raise ProblemException(status=404, detail="The passkey was not found.")
        await self._commit()

    # -- Owner profile ------------------------------------------------------

    async def get_me(self, *, user_id: str) -> User:
        return await self._load_owner(user_id)

    async def update_me(
        self,
        *,
        user_id: str,
        session_id: str,
        display_name: str | None,
        locale: UserLocale | None,
        time_zone: str | None = None,
    ) -> User:
        user = await self._load_owner(user_id)
        if display_name is not None:
            user.display_name = display_name
        if locale is not None:
            user.locale = locale
        if time_zone is not None:
            # FEAT-005, FEAT-012: the next digest and the next quiet window not
            # yet started use the new zone; an in-progress window is untouched.
            user.time_zone = time_zone
        await self._commit()
        if display_name is not None:
            self._analytics.emit(
                EVENT_PROFILE_COMPLETED,
                user_id=user.id,
                session_id=session_id,
                locale=user.locale.value,
                properties={"locale": user.locale.value},
            )
        return user

    async def delete_me(self, *, user_id: str) -> User:
        """Accept the deletion request and record the 30-day removal window.

        FEAT-001, FEAT-015, and NFR-031 make one transaction: the deletion time,
        the out-of-use state, the passkey removal, every open thread close, and
        every pending approval lapse commit together. The refresh credential is
        revoked once the request is durable. The returned projection carries the
        scheduled date so the pending-deletion notice can read it.
        """
        user = await self._stores.users.get_by_id(user_id)
        if user is None:
            raise ProblemException(status=401, detail="The session is no longer valid.")
        if user.deletion_scheduled_for is not None or user.status is UserStatus.DELETED:
            raise ProblemException(
                status=409, detail="This account is already scheduled for deletion."
            )
        now = self._clock()
        # FEAT-001, NFR-013: the credentials go with the account in the same unit
        # of work, so no registered passkey can sign in after deletion.
        await self._stores.passkeys.delete_for_user(user_id)
        if self._account_records is not None:
            # FEAT-015: every open thread closes once and an unanswered approval
            # lapses without executing; both join this unit of work.
            await self._account_records.close(user_id=user_id, at=now)
        user.status = UserStatus.DELETED
        user.deletion_scheduled_for = now + DELETION_WINDOW
        await self._commit()
        await self._refresh_tokens.revoke_all_for_user(user_id)
        return user

    # -- Profile photo ------------------------------------------------------

    async def upload_photo(
        self,
        *,
        user_id: str,
        data: bytes,
        content_type: str | None,
        replace: bool,
    ) -> User:
        user = await self._load_owner(user_id)
        image = detect_image(data)
        declared = content_type.split(";")[0].strip().lower() if content_type else None
        if (
            len(data) > MAX_PHOTO_BYTES
            or image is None
            or (declared is not None and declared not in _IMAGE_TYPES.values())
        ):
            raise ProblemException(status=422, detail=_UNSUPPORTED_PHOTO)
        if user.photo_url is not None and not replace:
            raise ProblemException(
                status=409, detail="A profile photo already exists. Replace or remove it first."
            )
        if user.photo_url is None and replace:
            raise ProblemException(
                status=404, detail="There is no profile photo to replace."
            )
        store = self._require_photo_store()
        extension, media_type = image
        key = f"users/{user.id}/photo/{uuid4().hex}.{extension}"
        try:
            await store.put(key, data, media_type)
        except PhotoStoreError as exc:
            raise ProblemException(
                status=500, detail="The photo could not be stored. Try again."
            ) from exc

        previous = user.photo_url
        user.photo_url = key
        await self._commit()
        if previous is not None:
            await self._delete_quietly(previous)
        return user

    async def remove_photo(self, *, user_id: str) -> None:
        user = await self._load_owner(user_id)
        if user.photo_url is None:
            return
        previous = user.photo_url
        user.photo_url = None
        await self._commit()
        await self._delete_quietly(previous)

    async def read_photo(self, *, user_id: str) -> tuple[bytes, str]:
        """Return the owner's photo bytes and stored image type (NFR-038)."""
        user = await self._load_owner(user_id)
        key = user.photo_url
        if key is None:
            raise ProblemException(status=404, detail="There is no profile photo to read.")
        extension = key.rsplit(".", 1)[-1].lower()
        media_type = _IMAGE_TYPES.get(extension)
        if media_type is None:
            raise _unreadable_photo()
        store = self._require_photo_store()
        try:
            data = await store.get(key)
        except PhotoStoreError as exc:
            raise ProblemException(
                status=500, detail="The photo could not be read. Try again."
            ) from exc
        # The object was validated on upload; re-checking the signature and size
        # keeps the read within NFR-038 even if the bucket was changed out of band.
        image = detect_image(data)
        if image is None or image[1] != media_type or len(data) > MAX_PHOTO_BYTES:
            raise _unreadable_photo()
        return data, media_type

    async def _delete_quietly(self, key: str) -> None:
        store = self._photos
        if store is None:
            return
        try:
            await store.delete(key)
        except PhotoStoreError:
            # The account no longer references the object; retention removal is
            # retried by the deletion worker (NFR-038, NFR-031).
            logger.warning("profile photo object was not removed")

    # -- Internals ----------------------------------------------------------

    async def _prepare_registration_address(self, existing: User | None) -> None:
        """Refuse a pending-deletion address or clear the account past its window.

        FEAT-001 and NFR-031: while ``User.deletionScheduledFor`` is in the
        future the address cannot create an account. Once it has passed, removal
        completes in this unit of work so the fresh account starts with no
        profile, shadow, memories, messages, actions, connections, invites,
        blocks, friendships, or reports from the deleted account.
        """
        if existing is None:
            return
        scheduled = existing.deletion_scheduled_for
        if scheduled is None:
            raise _duplicate_account()
        if _as_utc(scheduled) > self._clock():
            raise _deletion_pending()
        if self._account_records is not None:
            await self._account_records.remove(user=existing)
        else:
            # A service built without the cross-module port (unit fakes) still
            # frees the address; production always supplies the port.
            await self._stores.users.delete(existing)

    async def _create_account(
        self,
        *,
        email: str,
        tone: ShadowTone,
        credential: VerifiedCredential | None,
        time_zone: str | None = None,
        attested: bool = True,
    ) -> Session:
        user = new_user(
            email=email,
            display_name=DEFAULT_DISPLAY_NAME,
            locale=UserLocale.EN_US,
            time_zone=time_zone or DEFAULT_TIME_ZONE,
            age_attested_at=self._clock() if attested else None,
            status=UserStatus.ACTIVE if attested else UserStatus.PENDING,
        )
        try:
            await self._stores.users.add(user)
        except IntegrityError as exc:
            raise _duplicate_account() from exc
        await self._shadows.create_default(user.id)
        # FEAT-005: the policy module owns the first-run rules. The seed and the
        # credential join this account's unit of work so the defaults, the
        # passkey, and the account commit together, never in a second transaction.
        await self._policy.seed_defaults(user.id, commit=False)
        if credential is not None:
            await self._passkeys.register_credential(user_id=user.id, verified=credential)
        await self._commit()
        session = await self._issue_session(user)
        self._emit_account_events(user, tone=tone, session_id=session.session_id)
        return session.session

    async def _issue_session(self, user: User) -> _IssuedSession:
        access_token, principal = await self._sessions.create(
            user_id=user.id, role=user.role
        )
        refresh_token, _ = await self._refresh_tokens.issue(
            user_id=user.id, session_id=principal.sessionId
        )
        session = Session(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="Bearer",
            expires_in=self._access_ttl,
            user=UserRead.model_validate(user),
        )
        return _IssuedSession(session=session, session_id=principal.sessionId)

    def _emit_account_events(self, user: User, *, tone: ShadowTone, session_id: str | None) -> None:
        self._analytics.emit(
            EVENT_ACCOUNT_CREATED,
            user_id=user.id,
            session_id=session_id,
            locale=user.locale.value,
            properties={"locale": user.locale.value},
        )
        if user.age_attested_at is not None:
            self._analytics.emit(
                EVENT_AGE_ATTESTED,
                user_id=user.id,
                session_id=session_id,
                locale=user.locale.value,
                properties={"status": user.status.value},
            )
        self._analytics.emit(
            EVENT_SHADOW_CREATED,
            user_id=user.id,
            session_id=session_id,
            locale=user.locale.value,
            properties={"tone": tone.value},
        )

    async def _record_attestation(self, user: User, *, session_id: str) -> None:
        """Move a pending account to active and record the attestation time."""
        if user.status is not UserStatus.PENDING:
            return
        user.age_attested_at = self._clock()
        user.status = UserStatus.ACTIVE
        await self._commit()
        self._analytics.emit(
            EVENT_AGE_ATTESTED,
            user_id=user.id,
            session_id=session_id,
            locale=user.locale.value,
            properties={"status": user.status.value},
        )

    async def ensure_active(self, *, user_id: str) -> User:
        """Refuse a pending account for contact, messaging, or delegated action."""
        user = await self._load_owner(user_id)
        if user.status is UserStatus.PENDING:
            raise ProblemException(
                status=403,
                detail="Confirm you are 18 or older before using this feature.",
            )
        return user

    async def _load_owner(self, user_id: str) -> User:
        user = await self._stores.users.get_by_id(user_id)
        if user is None:
            raise ProblemException(status=401, detail="The session is no longer valid.")
        if user.status in {UserStatus.SUSPENDED, UserStatus.DELETED}:
            raise ProblemException(status=403, detail="This account is not available.")
        return user

    def _require_photo_store(self) -> PhotoStore:
        if self._photos is None:
            raise ProblemException(status=500, detail="Photo storage is unavailable.")
        return self._photos


class _IssuedSession:
    """A session response and the access session id it was issued under."""

    __slots__ = ("session", "session_id")

    def __init__(self, *, session: Session, session_id: str) -> None:
        self.session = session
        self.session_id = session_id


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _duplicate_account() -> ProblemException:
    return ProblemException(
        status=409,
        detail="This email already has an account. Sign in instead.",
    )


def _deletion_pending() -> ProblemException:
    # FEAT-001 alternate path D, Screen 3: the address cannot be reused until
    # the 30-day removal window closes.
    return ProblemException(
        status=409,
        detail=(
            "This address cannot be used to create an account until its deletion "
            "completes. Try again after the 30-day removal window."
        ),
    )


def _unreadable_photo() -> ProblemException:
    return ProblemException(status=500, detail="The stored photo could not be read.")
