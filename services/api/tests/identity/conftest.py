"""Test harness for the identity and shadow routes.

The route surface runs against the real token, attestation, code, and session
stores on the in-memory Redis double, and against in-memory account, shadow, and
policy stores. Passkeys, mail, the object store, and analytics are boundary fakes:
their production implementations are exercised in their own unit tests.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

_API_ROOT = Path(__file__).resolve().parents[2]
if str(_API_ROOT) not in sys.path:
    sys.path.insert(0, str(_API_ROOT))

from app.gateway.principal import SessionStore  # noqa: E402
from app.identity.dependencies import get_identity_service  # noqa: E402
from app.identity.passkeys import (  # noqa: E402
    AssertionResult,
    Challenge,
    PasskeyError,
    VerifiedCredential,
)
from app.identity.repository import IdentityStores  # noqa: E402
from app.identity.router import router as identity_router  # noqa: E402
from app.identity.service import IdentityService  # noqa: E402
from app.identity.tokens import AttestationStore, EmailCodeStore, RefreshTokenStore  # noqa: E402
from app.main import create_app  # noqa: E402
from app.persistence.models import Shadow  # noqa: E402
from app.persistence.models._common import new_identifier, utcnow  # noqa: E402
from app.persistence.models.enums import (  # noqa: E402
    ShadowStatus,
    ShadowTone,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.policy.service import PolicyService  # noqa: E402
from app.settings import Settings  # noqa: E402
from app.shadows.dependencies import get_shadow_service  # noqa: E402
from app.shadows.router import router as shadow_router  # noqa: E402
from app.shadows.service import ShadowService  # noqa: E402
from tests.policy.helpers import InMemoryPolicyStore  # noqa: E402


class FakeUserStore:
    """In-memory accounts with the same normalization the SQL store applies."""

    def __init__(self) -> None:
        self.rows: dict[str, Any] = {}
        self.conflict_on_add = False

    async def get_by_id(self, user_id: str) -> Any | None:
        return self.rows.get(user_id)

    async def get_by_email(self, email: str) -> Any | None:
        normalized = email.strip().lower()
        return next((row for row in self.rows.values() if row.email == normalized), None)

    async def add(self, user: Any) -> None:
        if self.conflict_on_add:
            from sqlalchemy.exc import IntegrityError

            raise IntegrityError("INSERT", {}, Exception("duplicate key value"))
        if user.id is None:
            user.id = new_identifier()
        if user.created_at is None:
            user.created_at = utcnow()
        self.rows[user.id] = user


class FakeShadowStore:
    def __init__(self) -> None:
        self.rows: dict[str, Any] = {}

    async def get_for_user(self, user_id: str) -> Any | None:
        return self.rows.get(user_id)

    async def add(self, shadow: Any) -> None:
        if shadow.id is None:
            shadow.id = new_identifier()
        if shadow.created_at is None:
            shadow.created_at = utcnow()
        self.rows[shadow.user_id] = shadow


class FakeTransaction:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


class FakePasskeyService:
    """Passkey boundary double with a configurable assertion account."""

    def __init__(self) -> None:
        self.assertion_user_id: str | None = None
        self.registration_error: str | None = None
        self.assertion_error: str | None = None
        self.registered: list[tuple[str, VerifiedCredential]] = []

    async def registration_options(self, email: str) -> Challenge:
        return Challenge(
            challenge_id="registration-challenge",
            public_key={"challenge": "abc", "rp": {"id": "localhost"}},
            expires_at=datetime.now(UTC) + timedelta(minutes=5),
        )

    async def sign_in_options(self, email: str) -> Challenge:
        return Challenge(
            challenge_id="sign-in-challenge",
            public_key={"challenge": "abc", "allowCredentials": []},
            expires_at=datetime.now(UTC) + timedelta(minutes=5),
        )

    async def verify_registration(
        self, *, email: str, challenge_id: str, credential: dict
    ) -> VerifiedCredential:
        if self.registration_error is not None:
            raise PasskeyError(self.registration_error)
        return VerifiedCredential(
            credential_id="credential-1",
            public_key=b"cose-key",
            sign_count=0,
            transports=("internal",),
        )

    async def verify_assertion(
        self, *, challenge_id: str, credential: dict
    ) -> AssertionResult:
        if self.assertion_error is not None:
            raise PasskeyError(self.assertion_error)
        if self.assertion_user_id is None:
            raise PasskeyError("The credential is not registered.")
        return AssertionResult(user_id=self.assertion_user_id, sign_count=1)

    async def register_credential(
        self, *, user_id: str, verified: VerifiedCredential
    ) -> None:
        self.registered.append((user_id, verified))


class FakePasskeyStore:
    """In-memory ``PasskeyCredential`` rows for the route harness."""

    def __init__(self) -> None:
        self.rows: dict[str, Any] = {}
        self.ids: dict[str, str] = {}
        self.deleted_for_user: list[str] = []

    async def save(self, credential: Any) -> None:
        from dataclasses import replace

        created_at = credential.created_at or utcnow()
        self.rows[credential.credential_id] = replace(
            credential,
            created_at=created_at,
            last_used_at=credential.last_used_at or created_at,
        )
        self.ids.setdefault(credential.credential_id, new_identifier())

    async def get(self, credential_id: str) -> Any | None:
        return self.rows.get(credential_id)

    async def list_for_user(
        self, user_id: str, *, cursor: str | None, limit: int
    ) -> list[Any]:
        from app.identity.pagination import decode_cursor
        from app.identity.repository import PasskeyCredentialSummary

        rows = [row for row in self.rows.values() if row.user_id == user_id]
        ordered = sorted(
            rows,
            key=lambda row: (row.created_at, self.ids[row.credential_id]),
            reverse=True,
        )
        if cursor is not None:
            timestamp, identifier = decode_cursor(cursor)
            ordered = [
                row
                for row in ordered
                if (row.created_at, self.ids[row.credential_id])
                < (timestamp, identifier)
            ]
        return [
            PasskeyCredentialSummary(
                id=self.ids[row.credential_id],
                transports=" ".join(row.transports),
                created_at=row.created_at,
                last_used_at=row.last_used_at,
            )
            for row in ordered[: limit + 1]
        ]

    async def delete_owned(self, user_id: str, passkey_id: str) -> bool:
        for credential_id, identifier in list(self.ids.items()):
            if identifier != passkey_id or self.rows[credential_id].user_id != user_id:
                continue
            del self.rows[credential_id]
            del self.ids[credential_id]
            return True
        return False

    async def record_assertion(
        self, credential_id: str, *, sign_count: int, used_at: Any
    ) -> None:
        credential = self.rows.get(credential_id)
        if credential is not None:
            self.rows[credential_id] = type(credential)(
                credential_id=credential.credential_id,
                user_id=credential.user_id,
                public_key=credential.public_key,
                sign_count=sign_count,
                transports=credential.transports,
                created_at=credential.created_at,
                last_used_at=used_at,
            )

    async def delete_for_user(self, user_id: str) -> None:
        self.deleted_for_user.append(user_id)
        for credential_id, credential in list(self.rows.items()):
            if credential.user_id == user_id:
                del self.rows[credential_id]
                self.ids.pop(credential_id, None)


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str, int]] = []
        self.fail = False

    async def send_login_code(self, email: str, code: str, *, minutes: int) -> None:
        self._record("sign_in", email, code, minutes)

    async def send_registration_code(self, email: str, code: str, *, minutes: int) -> None:
        self._record("registration", email, code, minutes)

    def _record(self, kind: str, email: str, code: str, minutes: int) -> None:
        if self.fail:
            raise OSError("mail transport down")
        self.sent.append((kind, email, code, minutes))


class FakePhotoStore:
    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}
        self.deleted: list[str] = []
        self.fail = False

    async def put(self, key: str, data: bytes, content_type: str) -> None:
        if self.fail:
            from app.identity.storage import PhotoStoreError

            raise PhotoStoreError("object store down")
        self.objects[key] = (data, content_type)

    async def get(self, key: str) -> bytes:
        if self.fail:
            from app.identity.storage import PhotoStoreError

            raise PhotoStoreError("object store down")
        stored = self.objects.get(key)
        if stored is None:
            from app.identity.storage import PhotoStoreError

            raise PhotoStoreError("object missing")
        return stored[0]

    async def delete(self, key: str) -> None:
        if self.fail:
            from app.identity.storage import PhotoStoreError

            raise PhotoStoreError("object store down")
        self.deleted.append(key)
        self.objects.pop(key, None)


class RecordingAnalytics:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, object]]] = []

    def emit(
        self,
        event_id: str,
        *,
        user_id: str,
        session_id: str | None,
        locale: str,
        properties: dict[str, object],
    ) -> None:
        self.events.append(
            (
                event_id,
                {
                    "userId": user_id,
                    "sessionId": session_id,
                    "locale": locale,
                    **properties,
                },
            )
        )


@dataclass
class Harness:
    service: IdentityService
    shadow_service: ShadowService
    users: FakeUserStore
    policies: InMemoryPolicyStore
    shadows: FakeShadowStore
    passkeys: FakePasskeyService
    passkey_store: FakePasskeyStore
    emails: FakeEmailSender
    photos: FakePhotoStore
    analytics: RecordingAnalytics
    sessions: SessionStore
    refresh_tokens: RefreshTokenStore
    attestations: AttestationStore
    transaction: FakeTransaction
    issued_tokens: list[str] = field(default_factory=list)

    def add_user(
        self,
        *,
        email: str = "dana@example.com",
        display_name: str = "Dana Whitfield",
        role: UserRole = UserRole.USER,
        status: UserStatus = UserStatus.ACTIVE,
        photo_url: str | None = None,
        pending: bool = False,
    ) -> Any:
        from app.identity.repository import new_user

        user = new_user(
            email=email,
            display_name=display_name,
            locale=UserLocale.EN_US,
            age_attested_at=None if pending else utcnow(),
            status=UserStatus.PENDING if pending else status,
            role=role,
        )
        user.id = new_identifier()
        user.created_at = utcnow()
        user.photo_url = photo_url
        self.users.rows[user.id] = user
        self.shadows.rows[user.id] = Shadow(
            id=new_identifier(),
            user_id=user.id,
            name="Your shadow",
            tone=ShadowTone.PLAIN,
            status=ShadowStatus.ACTIVE,
            model_version="test-model",
            created_at=utcnow(),
        )
        return user

    async def token_for(self, user: Any) -> str:
        token, _ = await self.sessions.create(user_id=user.id, role=user.role)
        self.issued_tokens.append(token)
        return token

    async def headers_for(self, user: Any) -> dict[str, str]:
        return {"Authorization": f"Bearer {await self.token_for(user)}"}


@pytest.fixture
def harness(settings: Settings, fake_redis: Any) -> Harness:
    users = FakeUserStore()
    policies = InMemoryPolicyStore()
    shadows = FakeShadowStore()
    passkeys = FakePasskeyService()
    passkey_store = FakePasskeyStore()
    emails = FakeEmailSender()
    photos = FakePhotoStore()
    analytics = RecordingAnalytics()
    transaction = FakeTransaction()
    sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    refresh_tokens = RefreshTokenStore(fake_redis, settings.refresh_token_ttl_days)
    attestations = AttestationStore(fake_redis, 900)
    shadow_service = ShadowService(
        shadows=shadows, model_version="test-model", commit=transaction.commit
    )
    service = IdentityService(
        stores=IdentityStores(users=users, passkeys=passkey_store),
        shadows=shadow_service,
        policy=PolicyService(policies),
        passkeys=passkeys,
        attestations=attestations,
        email_codes=EmailCodeStore(fake_redis, ttl_seconds=600, max_attempts=5),
        refresh_tokens=refresh_tokens,
        sessions=sessions,
        analytics=analytics,
        email_sender=emails,
        photos=photos,
        commit=transaction.commit,
        access_token_ttl_seconds=settings.access_token_ttl_seconds,
        email_code_ttl_seconds=600,
    )
    return Harness(
        service=service,
        shadow_service=shadow_service,
        users=users,
        policies=policies,
        shadows=shadows,
        passkeys=passkeys,
        passkey_store=passkey_store,
        emails=emails,
        photos=photos,
        analytics=analytics,
        sessions=sessions,
        refresh_tokens=refresh_tokens,
        attestations=attestations,
        transaction=transaction,
    )


@pytest.fixture
def client(settings: Settings, fake_redis: Any, harness: Harness) -> Iterator[TestClient]:
    app = create_app(settings)
    app.state.redis = fake_redis
    app.state.sessions = harness.sessions
    app.include_router(identity_router, prefix="/v1")
    app.include_router(shadow_router, prefix="/v1")
    app.dependency_overrides[get_identity_service] = lambda: harness.service
    app.dependency_overrides[get_shadow_service] = lambda: harness.shadow_service
    test_client = TestClient(app)
    try:
        yield test_client
    finally:
        test_client.close()


@pytest.fixture
def problem():
    """Assert the typed RFC 9457 envelope every failure carries."""

    def check(
        response: Any, status: int, *, contains: str | None = None
    ) -> dict[str, Any]:
        assert response.status_code == status, response.text
        assert response.headers["content-type"].startswith("application/problem+json")
        payload = response.json()
        assert payload["status"] == status
        assert payload["title"]
        assert payload["detail"]
        assert payload["type"].startswith("https://umbra.app/problems/")
        assert payload["correlationId"]
        if contains is not None:
            assert contains.lower() in payload["detail"].lower()
        return payload

    return check
