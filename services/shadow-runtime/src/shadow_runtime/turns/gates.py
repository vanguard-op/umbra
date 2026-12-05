"""Output gates for a validated message draft (FEAT-009, FEAT-011, FEAT-013).

Order matters: the disclosure label and first-message line are applied first, the
reply is shortened to the configured limit, and only then does the Safety Service
classify the text that would actually be delivered. A held or flagged draft never
returns a reply.
"""

from __future__ import annotations

from dataclasses import dataclass

from shadow_runtime.clients import ClientFailure, SafetyClient
from shadow_runtime.config import Settings
from shadow_runtime.errors import SafetyHold
from shadow_runtime.models.capabilities import ConversationDraft
from shadow_runtime.models.domain import SafetyCheckRequest
from shadow_runtime.models.entities import ThreadView
from shadow_runtime.turns.artifacts import TemplateStore


@dataclass(frozen=True)
class GatedReply:
    """The reply body and label that passed every gate."""

    body: str
    disclosureLabel: str


async def apply_output_gates(
    draft: ConversationDraft,
    thread: ThreadView,
    *,
    templates: TemplateStore,
    safety: SafetyClient,
    settings: Settings,
) -> GatedReply:
    """Apply disclosure, length, and safety gates to one draft."""
    values = {"shadowName": thread.shadowName, "ownerName": thread.ownerDisplayName}

    label = templates.render("message_label", values)
    body = draft.body.strip()
    if thread.firstShadowMessage:
        disclosure = templates.render("first_message_disclosure", values)
        if not body.startswith(disclosure):
            body = f"{disclosure}\n\n{body}"
    body = _shorten(body, settings.reply_max_length)

    try:
        classification = await safety.check(
            SafetyCheckRequest(
                threadId=thread.thread.id,
                senderType="shadow",
                direction="outgoing",
                body=body,
                participantAgeStatus="unknown",
            )
        )
    except ClientFailure as exc:
        # FEAT-011: an unavailable classifier holds the message; it never sends.
        raise SafetyHold("The safety check did not complete.") from exc

    if classification.decision != "allow":
        raise SafetyHold("The reply was held for a safety review.")

    return GatedReply(body=body, disclosureLabel=label)


def _shorten(body: str, limit: int) -> str:
    """Trim a reply to ``limit`` without leaving a broken word."""
    if len(body) <= limit:
        return body
    clipped = body[:limit]
    boundary = max(
        clipped.rfind(". "),
        clipped.rfind("! "),
        clipped.rfind("? "),
        clipped.rfind("\n"),
    )
    if boundary >= limit // 2:
        return clipped[: boundary + 1].rstrip()
    space = clipped.rfind(" ")
    if space > 0:
        return clipped[:space].rstrip()
    return clipped
