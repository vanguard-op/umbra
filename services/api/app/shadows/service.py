"""Shadow rules: creation defaults, owner edits, and the tone preview (FEAT-001,
FEAT-013; C-001).

A shadow is created with the account so the owner never exists without one. The
owner controls only the name and tone; status and model version are server-owned
(C-001 ``shadows/me``).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.errors import ProblemException
from app.persistence.models import Shadow
from app.persistence.models.enums import (
    EmojiUse,
    ReplyLength,
    ShadowFormality,
    ShadowStatus,
    ShadowTone,
)
from app.shadows.repository import ShadowStore
from app.shadows.telemetry import ShadowAnalytics

DEFAULT_SHADOW_NAME = "Your shadow"
DEFAULT_SHADOW_TONE = ShadowTone.PLAIN
# schema.md: the three voice adjustments start at neutral, balanced, and sparing.
DEFAULT_SHADOW_FORMALITY = ShadowFormality.NEUTRAL
DEFAULT_REPLY_LENGTH = ReplyLength.BALANCED
DEFAULT_EMOJI_USE = EmojiUse.SPARING

# C-001: the preview is a static example when no model produced it. Phase 1 binds
# no generation capability to this surface, so the static example is the declared
# response and ``generated`` is false (FEAT-013, Screen 5).
_TONE_PREVIEWS: dict[ShadowTone, str] = {
    ShadowTone.PLAIN: (
        "I can make that work. I'll confirm the plan with you before I commit to anything."
    ),
    ShadowTone.WARM: (
        "That sounds lovely — I'd be glad to help set it up. "
        "I'll check the details with you first."
    ),
    ShadowTone.FORMAL: (
        "I am able to arrange this. I will confirm the details with you before proceeding."
    ),
}


@dataclass(frozen=True)
class Preview:
    text: str
    generated: bool = False
    model_version: str | None = None


class ShadowService:
    """Reads and edits the owner's shadow and returns tone previews."""

    def __init__(
        self,
        *,
        shadows: ShadowStore,
        model_version: str,
        commit: Callable[[], Awaitable[None]],
        analytics: ShadowAnalytics | None = None,
    ) -> None:
        self._shadows = shadows
        self._model_version = model_version
        self._commit = commit
        self._analytics = analytics or ShadowAnalytics()

    async def create_default(self, user_id: str) -> Shadow:
        """Create the shadow a new account receives; the caller commits."""
        shadow = Shadow(
            user_id=user_id,
            name=DEFAULT_SHADOW_NAME,
            tone=DEFAULT_SHADOW_TONE,
            formality=DEFAULT_SHADOW_FORMALITY,
            reply_length=DEFAULT_REPLY_LENGTH,
            emoji_use=DEFAULT_EMOJI_USE,
            status=ShadowStatus.ACTIVE,
            model_version=self._model_version,
        )
        await self._shadows.add(shadow)
        return shadow

    async def get_for_owner(self, user_id: str) -> Shadow:
        shadow = await self._shadows.get_for_user(user_id)
        if shadow is None:
            raise ProblemException(status=404, detail="No shadow was found for this account.")
        return shadow

    async def update_for_owner(
        self,
        user_id: str,
        *,
        name: str | None,
        tone: ShadowTone | None,
        formality: ShadowFormality | None,
        reply_length: ReplyLength | None,
        emoji_use: EmojiUse | None,
    ) -> Shadow:
        shadow = await self.get_for_owner(user_id)
        if name is not None:
            shadow.name = name
        voice_changed = False
        if tone is not None and shadow.tone != tone:
            shadow.tone = tone
            voice_changed = True
        if formality is not None and shadow.formality != formality:
            shadow.formality = formality
            voice_changed = True
        if reply_length is not None and shadow.reply_length != reply_length:
            shadow.reply_length = reply_length
            voice_changed = True
        if emoji_use is not None and shadow.emoji_use != emoji_use:
            shadow.emoji_use = emoji_use
            voice_changed = True
        await self._commit()
        if voice_changed:
            self._analytics.voice_updated(user_id=user_id, tone=shadow.tone.value)
        return shadow

    async def preview(self, tone: ShadowTone) -> Preview:
        return Preview(text=_TONE_PREVIEWS[tone])
