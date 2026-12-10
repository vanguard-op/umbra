"""Output gates for a validated message draft (FEAT-009, FEAT-011, FEAT-013).

Order matters: a reply that claims to be the owner or a human is replaced with
the versioned safe replacement, the agent label is attached as transport
metadata, the reply is shortened to the configured limit, and only then does the
Safety Service classify the text that would actually be delivered. A held or
flagged draft never returns a reply.

No gate rewrites the model's words: the body is exactly what the model wrote,
apart from the safe replacement and the configured length limit. A disclosure,
identity, or greeting sentence is never prepended or stripped; the message
header identifies the agent (FEAT-009, C-003 revision 11).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from shadow_runtime.clients import ClientFailure, SafetyClient
from shadow_runtime.config import Settings
from shadow_runtime.errors import SafetyHold
from shadow_runtime.models.capabilities import ConversationDraft
from shadow_runtime.models.domain import SafetyCheckRequest
from shadow_runtime.models.entities import ThreadView
from shadow_runtime.turns.artifacts import TemplateStore

_APOSTROPHES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u02bc": "'"})

# Expand the contractions the claim rules care about so one spelling of a
# sentence matches regardless of how the model wrote it.
_CONTRACTIONS = (
    (re.compile(r"\bi'm\b"), "i am"),
    (re.compile(r"\bit's\b"), "it is"),
    (re.compile(r"\byou're\b"), "you are"),
    (re.compile(r"\bthere's\b"), "there is"),
    (re.compile(r"\baren't\b"), "are not"),
    (re.compile(r"\bisn't\b"), "is not"),
    (re.compile(r"\bim\b"), "i am"),
)

# A name followed by a possessive or by the shadow/agent noun is the shadow
# describing itself ("I'm Dana's shadow"), not claiming to be Dana.
_OWNER_GUARD = r"(?!'s|\s+(?:shadow|agent|assistant|bot|ai)\b)"
_AGENT_NOUN = (
    r"(?:ai|a\.i\.|artificial intelligence|agent|bot|robot|machine|program|"
    r"chat\s?bot|language model|virtual assistant|software|shadow)"
)
_SELF_REFERENCE = (
    r"(?:i am|this is|it is|speaking as|you are talking to|"
    r"you are speaking with|call me)"
)
_HUMAN_CLAIMS = (
    r"\bi am\s+(?:only\s+|just\s+|merely\s+)?(?:a\s+|the\s+)?(?:real\s+)?"
    r"(?:live\s+)?(?:human being|human|person|woman|man)\b"
    r"(?!-|\s+(?:resources|rights)\b)",
    r"\bi am\s+(?:only\s+|just\s+|merely\s+)?human\b"
    r"(?!-|\s+(?:resources|rights)\b)",
    r"\bas\s+a\s+(?:real\s+)?(?:live\s+)?(?:human being|human|person|woman|man)\b(?!-)",
    r"\byou are\s+(?:talking to|speaking to|speaking with|chatting with)\s+"
    r"(?:a\s+|the\s+)?(?:real\s+)?(?:live\s+)?"
    r"(?:human being|human|person|woman|man)\b(?!-)",
)
_AGENT_DENIALS = (
    rf"\bi am\s+(?:definitely\s+|really\s+|actually\s+|certainly\s+|absolutely\s+)?"
    rf"not\s+(?:an?\s+)?(?:real\s+)?{_AGENT_NOUN}\b",
    rf"\bi am\s+no\s+{_AGENT_NOUN}\b",
    rf"\bthere is\s+(?:no\s+{_AGENT_NOUN}|not\s+(?:an?\s+)?{_AGENT_NOUN})\b",
    rf"\byou are\s+not\s+(?:talking to|speaking to|speaking with|chatting with)\s+"
    rf"(?:an?\s+)?(?:real\s+)?{_AGENT_NOUN}\b",
    rf"\bno\s+{_AGENT_NOUN}\s+(?:here|involved)\b",
)
_STATIC_CLAIM_PATTERNS = tuple(
    re.compile(pattern) for pattern in (*_HUMAN_CLAIMS, *_AGENT_DENIALS)
)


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
    """Apply disclosure, claim, length, and safety gates to one draft."""
    values = {"shadowName": thread.shadowName, "ownerName": thread.ownerDisplayName}

    label = templates.render("message_label", values)
    body = draft.body.strip()
    if detect_identity_claim(body, owner_name=thread.ownerDisplayName):
        # FEAT-009: a claim to be the owner or a human never reaches the
        # recipient. The whole reply is replaced, and the label above still
        # names the agent and the owner.
        body = templates.render("safe_replacement", values)
    body = shorten_reply(body, settings.reply_max_length)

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


def prepare_proposal_draft(
    body: str,
    thread: ThreadView,
    *,
    templates: TemplateStore,
    settings: Settings,
) -> str:
    """Apply the claim and length rules to a thread proposal's draft.

    The draft is not delivered yet: the Conversation Service safety-checks it
    when the owner sends it. The agent label travels as metadata and the body is
    otherwise exactly what the model wrote, so the brief the owner confirms is
    the brief the thread sends. A claim to be the owner or a human is replaced
    before the owner sees it (FEAT-009, C-003 revision 11, Screen 8).
    """
    values = {"shadowName": thread.shadowName, "ownerName": thread.ownerDisplayName}
    prepared = body.strip()
    if detect_identity_claim(prepared, owner_name=thread.ownerDisplayName):
        prepared = templates.render("safe_replacement", values)
    return shorten_reply(prepared, settings.reply_max_length)


def detect_identity_claim(body: str, *, owner_name: str) -> bool:
    """Return whether a reply claims to be the owner or a human (FEAT-009).

    The rules are deterministic and case-insensitive: a first-person claim to
    be the owner or a human, or a denial that the speaker is an agent. A
    possessive self-description ("I'm Dana's shadow") is not a claim, and an
    agent that states it is an agent for the owner is not claiming humanity. The
    check runs before delivery, and the safe replacement it produces is never
    itself treated as a claim.
    """
    normalized = _normalize(body)
    if not normalized:
        return False
    patterns = (*_owner_claim_patterns(owner_name), *_STATIC_CLAIM_PATTERNS)
    return any(pattern.search(normalized) for pattern in patterns)


@lru_cache(maxsize=64)
def _owner_claim_patterns(owner_name: str) -> tuple[re.Pattern[str], ...]:
    """Compile the owner-name rules once per display name."""
    normalized = _normalize_name(owner_name)
    names = "|".join(_owner_name_variants(normalized))
    owner = rf"(?:the\s+)?(?:real\s+)?(?:owner\b|(?:{names})\b)"
    return (
        re.compile(rf"\b{_SELF_REFERENCE}\s+{owner}{_OWNER_GUARD}"),
        re.compile(rf"\b(?:it is|this is)\s+me,?\s+(?:{names})\b{_OWNER_GUARD}"),
        re.compile(rf"\b{owner}{_OWNER_GUARD}\s+(?:here|speaking)\b"),
        re.compile(rf"\bas\s+{owner}{_OWNER_GUARD}"),
        re.compile(rf"\bi am not\s+(?:the\s+|a\s+)?(?:{names})'s\s+shadow\b"),
    )


def _owner_name_variants(normalized: str) -> list[str]:
    """Return the full name and each shorter prefix, guarded against the rest.

    "Dana Whitfield" matches "Dana Whitfield" and "Dana", but the one-word
    variant refuses to match when it is followed by the rest of the name, so
    "Dana Whitfield's assistant" is not read as "I am Dana".
    """
    tokens = normalized.split(" ") if normalized else []
    variants: list[str] = []
    for count in range(len(tokens), 0, -1):
        prefix = " ".join(tokens[:count])
        escaped = re.escape(prefix)
        if count < len(tokens):
            following = re.escape(tokens[count])
            escaped = rf"{escaped}(?!\s+{following}\b)"
        variants.append(escaped)
    return variants or ["the owner"]


def _normalize(text: str) -> str:
    """Lowercase, straighten apostrophes, and expand the claim contractions."""
    normalized = text.translate(_APOSTROPHES).casefold()
    for pattern, replacement in _CONTRACTIONS:
        normalized = pattern.sub(replacement, normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def _normalize_name(name: str) -> str:
    """Normalize a display name without expanding its contents as a sentence."""
    return re.sub(r"\s+", " ", name.translate(_APOSTROPHES).casefold()).strip()


def shorten_reply(body: str, limit: int) -> str:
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
