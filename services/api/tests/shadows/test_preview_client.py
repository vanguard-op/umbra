"""The tone-preview runtime client (FEAT-013, C-003 revision 6)."""

from __future__ import annotations

import asyncio

import httpx

from app.persistence.models.enums import (
    EmojiUse,
    ReplyLength,
    ShadowFormality,
    ShadowTone,
)
from app.shadows.preview import (
    GeneratedPreview,
    HttpTonePreviewClient,
    TonePreviewConnection,
    ToneVoice,
)

_VOICE = ToneVoice(
    tone=ShadowTone.WARM,
    formality=ShadowFormality.CASUAL,
    reply_length=ReplyLength.BRIEF,
    emoji_use=EmojiUse.FREQUENT,
)


class FakeResponse:
    def __init__(self, status_code: int, payload) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class FakeClient:
    def __init__(self, *, response: FakeResponse | None = None, error=None) -> None:
        self.response = response
        self.error = error
        self.calls: list[tuple[str, dict]] = []

    async def __aenter__(self) -> FakeClient:
        return self

    async def __aexit__(self, *exc) -> bool:
        return False

    async def post(self, url: str, json: dict):
        self.calls.append((url, json))
        if self.error is not None:
            raise self.error
        return self.response


def _preview(monkeypatch, fake: FakeClient) -> GeneratedPreview | None:
    monkeypatch.setattr("app.shadows.preview.httpx.AsyncClient", lambda **kwargs: fake)
    client = HttpTonePreviewClient(
        TonePreviewConnection(base_url="http://runtime.test", timeout_seconds=1)
    )
    return asyncio.run(client.preview(_VOICE))


def test_the_request_carries_all_four_voice_values(monkeypatch):
    fake = FakeClient(
        response=FakeResponse(
            200,
            {
                "resultType": "reply",
                "reply": {"body": "Sounds good.", "intent": "proposal", "disclosureLabel": "x"},
                "versionStamps": {"modelVersion": "tone-model-9"},
            },
        )
    )

    preview = _preview(monkeypatch, fake)

    assert fake.calls == [
        (
            "http://runtime.test/internal/v1/turns",
            {
                "capability": "tone_preview",
                "voice": {
                    "tone": "warm",
                    "formality": "casual",
                    "replyLength": "brief",
                    "emojiUse": "frequent",
                },
            },
        )
    ]
    assert preview == GeneratedPreview(text="Sounds good.", model_version="tone-model-9")


def test_a_non_successful_runtime_answer_falls_back(monkeypatch):
    fake = FakeClient(response=FakeResponse(503, {"code": "model_unavailable"}))

    assert _preview(monkeypatch, fake) is None


def test_a_transport_failure_falls_back(monkeypatch):
    fake = FakeClient(error=httpx.ConnectError("boom"))

    assert _preview(monkeypatch, fake) is None


def test_a_malformed_runtime_answer_falls_back(monkeypatch):
    fake = FakeClient(response=FakeResponse(200, {"resultType": "handoff"}))

    assert _preview(monkeypatch, fake) is None
