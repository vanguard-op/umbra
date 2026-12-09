"""Tone preview runtime client (FEAT-013, C-001, C-003).

The gateway asks the Shadow Runtime's tone capability for one generated sample
reply. The boundary is private: the base URL comes from ``SHADOW_RUNTIME_URL``
and the timeout from ``SHADOW_RUNTIME_TIMEOUT_SECONDS```, matching the
conversation turn client.

A preview is best effort. A runtime, model, transport, or shape failure yields
``None`` so the route still answers with the declared static sample and
``generated: false`` rather than failing the owner's request (FEAT-013).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.persistence.models.enums import (
    EmojiUse,
    ReplyLength,
    ShadowFormality,
    ShadowTone,
)


@dataclass(frozen=True)
class ToneVoice:
    """The four shadow voice values one preview is generated from (FEAT-013)."""

    tone: ShadowTone
    formality: ShadowFormality
    reply_length: ReplyLength
    emoji_use: EmojiUse


@dataclass(frozen=True)
class GeneratedPreview:
    """One model-generated preview and the tone model that produced it."""

    text: str
    model_version: str


class TonePreviewClient(Protocol):
    """Generate one sample reply, or return ``None`` when it cannot."""

    async def preview(self, voice: ToneVoice) -> GeneratedPreview | None: ...


class NullTonePreviewClient:
    """A client that never generates; it keeps the static sample declared."""

    async def preview(self, voice: ToneVoice) -> GeneratedPreview | None:
        return None


@dataclass(frozen=True)
class TonePreviewConnection:
    """Where the private tone-capability boundary lives and its timeout."""

    base_url: str
    timeout_seconds: float

    @classmethod
    def from_environment(cls) -> TonePreviewConnection:
        return cls(
            base_url=os.environ.get(
                "SHADOW_RUNTIME_URL", "http://shadow-runtime.internal"
            ).rstrip("/"),
            timeout_seconds=float(os.environ.get("SHADOW_RUNTIME_TIMEOUT_SECONDS", "20")),
        )


class HttpTonePreviewClient:
    """Ask the Shadow Runtime's tone capability over C-003."""

    def __init__(self, connection: TonePreviewConnection) -> None:
        self._connection = connection

    async def preview(self, voice: ToneVoice) -> GeneratedPreview | None:
        body = {
            "capability": "tone_preview",
            "voice": {
                "tone": voice.tone.value,
                "formality": voice.formality.value,
                "replyLength": voice.reply_length.value,
                "emojiUse": voice.emoji_use.value,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=self._connection.timeout_seconds) as http:
                response = await http.post(
                    f"{self._connection.base_url}/internal/v1/turns", json=body
                )
        except httpx.HTTPError:
            return None
        if response.status_code != 200:
            return None
        try:
            payload = response.json()
        except ValueError:
            return None
        return _generated(payload)


def _generated(payload: object) -> GeneratedPreview | None:
    """Read the C-003 reply body and tone model version from one result."""
    if not isinstance(payload, dict):
        return None
    reply = payload.get("reply")
    stamps = payload.get("versionStamps")
    if payload.get("resultType") != "reply" or not isinstance(reply, dict):
        return None
    if not isinstance(stamps, dict):
        return None
    text = reply.get("body")
    model_version = stamps.get("modelVersion")
    if not isinstance(text, str) or not text.strip():
        return None
    if not isinstance(model_version, str) or not model_version:
        return None
    return GeneratedPreview(text=text, model_version=model_version)


__all__ = [
    "GeneratedPreview",
    "HttpTonePreviewClient",
    "NullTonePreviewClient",
    "TonePreviewClient",
    "TonePreviewConnection",
    "ToneVoice",
]
