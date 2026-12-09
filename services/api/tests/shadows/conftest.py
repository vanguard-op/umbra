"""Test harness for the shadow routes."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

_API_ROOT = Path(__file__).resolve().parents[2]
if str(_API_ROOT) not in sys.path:
    sys.path.insert(0, str(_API_ROOT))

from app.gateway.principal import SessionStore  # noqa: E402
from app.identity.repository import new_user  # noqa: E402
from app.main import create_app  # noqa: E402
from app.persistence.models import Shadow  # noqa: E402
from app.persistence.models._common import new_identifier, utcnow  # noqa: E402
from app.persistence.models.enums import (  # noqa: E402
    EmojiUse,
    ReplyLength,
    ShadowFormality,
    ShadowStatus,
    ShadowTone,
    UserLocale,
    UserRole,
)
from app.settings import Settings  # noqa: E402
from app.shadows.dependencies import get_shadow_service  # noqa: E402
from app.shadows.preview import GeneratedPreview, ToneVoice  # noqa: E402
from app.shadows.service import ShadowService  # noqa: E402


class FakeShadowStore:
    def __init__(self) -> None:
        self.rows: dict[str, Any] = {}

    async def get_for_user(self, user_id: str) -> Any | None:
        return self.rows.get(user_id)

    async def add(self, shadow: Any) -> None:
        self.rows[shadow.user_id] = shadow


class FakeTransaction:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


class FakePreviewClient:
    """Records the voice each preview asks for and returns a canned result."""

    def __init__(self) -> None:
        self.generated: GeneratedPreview | None = None
        self.voices: list[ToneVoice] = []

    async def preview(self, voice: ToneVoice) -> GeneratedPreview | None:
        self.voices.append(voice)
        return self.generated


@dataclass
class ShadowHarness:
    service: ShadowService
    shadows: FakeShadowStore
    sessions: SessionStore
    transaction: FakeTransaction
    previews: FakePreviewClient

    def add_owner(
        self,
        *,
        role: UserRole = UserRole.USER,
        with_shadow: bool = True,
        name: str = "Your shadow",
        tone: ShadowTone = ShadowTone.PLAIN,
        formality: ShadowFormality = ShadowFormality.NEUTRAL,
        reply_length: ReplyLength = ReplyLength.BALANCED,
        emoji_use: EmojiUse = EmojiUse.SPARING,
    ) -> Any:
        user = new_user(
            email=f"{new_identifier()}@example.com",
            display_name="Dana Whitfield",
            locale=UserLocale.EN_US,
            age_attested_at=utcnow(),
            role=role,
        )
        user.id = new_identifier()
        user.created_at = utcnow()
        if with_shadow:
            self.shadows.rows[user.id] = Shadow(
                id=new_identifier(),
                user_id=user.id,
                name=name,
                tone=tone,
                formality=formality,
                reply_length=reply_length,
                emoji_use=emoji_use,
                status=ShadowStatus.ACTIVE,
                model_version="test-model",
                created_at=utcnow(),
            )
        return user

    async def headers_for(self, user: Any) -> dict[str, str]:
        token, _ = await self.sessions.create(user_id=user.id, role=user.role)
        return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def harness(settings: Settings, fake_redis: Any) -> ShadowHarness:
    shadows = FakeShadowStore()
    transaction = FakeTransaction()
    previews = FakePreviewClient()
    service = ShadowService(
        shadows=shadows,
        model_version="test-model",
        commit=transaction.commit,
        previews=previews,
    )
    return ShadowHarness(
        service=service,
        shadows=shadows,
        sessions=SessionStore(fake_redis, settings.access_token_ttl_seconds),
        transaction=transaction,
        previews=previews,
    )


@pytest.fixture
def client(settings: Settings, fake_redis: Any, harness: ShadowHarness) -> Iterator[TestClient]:
    app = create_app(settings)
    app.state.redis = fake_redis
    app.state.sessions = harness.sessions
    app.dependency_overrides[get_shadow_service] = lambda: harness.service
    test_client = TestClient(app)
    try:
        yield test_client
    finally:
        test_client.close()


@pytest.fixture
def problem():
    def check(response: Any, status: int, *, contains: str | None = None) -> dict[str, Any]:
        assert response.status_code == status, response.text
        assert response.headers["content-type"].startswith("application/problem+json")
        payload = response.json()
        assert payload["status"] == status
        assert payload["detail"]
        assert payload["correlationId"]
        if contains is not None:
            assert contains.lower() in payload["detail"].lower()
        return payload

    return check
