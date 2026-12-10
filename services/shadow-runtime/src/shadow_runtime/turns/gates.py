"""Output gates for a validated message draft (FEAT-009, FEAT-011, FEAT-013).

Order matters: a reply that claims to be the owner or a human is replaced with
the versioned safe replacement, the disclosure label and first-message line are
applied, the reply is shortened to the configured limit, and only then does the
Safety Service classify the text that would actually be delivered. A held or
flagged draft never returns a reply.

A first message is normalized to one disclosure opener: when the draft already
opens with its own agent-and-owner disclosure, the gate keeps that opener
instead of prepending a second identity line, and when the gate does prepend the
versioned disclosure it drops a leading greeting or self-introduction so the
body starts with content (FEAT-009).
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

# A first-message disclosure states, in the draft's own words, that the sender
# is an agent acting for the named owner. These rules recognize that statement so
# the gate never prepends a second identity line (FEAT-009).
_DISCLOSURE_SELF = (
    r"(?:i am|this is|my name is|speaking as|"
    r"you are talking to|you are speaking with)"
)
_DISCLOSURE_ROLE = (
    r"(?:ai|a\.i\.|artificial intelligence|agent|bot|chat\s?bot|"
    r"virtual assistant|language model)"
)
_OWNER_RELATION = (
    r"(?:acting for|writing (?:on|for)|on behalf of|speaking for|representing|"
    r"authorized by|authorised by)"
)
# Only the opening sentences can carry the opener. Two is enough for a greeting
# followed by an introduction, and keeps the scan bounded.
_DISCLOSURE_SENTENCES = 2
_SENTENCE_END = re.compile(r"[.!?]+(?=\s|$)")

_GREETING_WORD = r"(?:hi|hello|hey|dear|good\s+(?:morning|afternoon|evening))"
_GREETING_NAME = r"(?:[A-Z][\w'\u2019-]*|there|all|everyone|everybody|folks|team|friend)"
_GREETING_PLEASANTRY = (
    r"(?:how are you(?: doing)?|hope (?:you(?:'re| are) well|all is well)|"
    r"nice to meet you)"
)
# A salutation that precedes the first content sentence: "Hi Riya, Dana is free"
# or "Hi Dana — I'm here", where a dash separates the name from the content.
_SALUTATION = re.compile(
    rf"^(?i:{_GREETING_WORD})(?:\s*,?\s*{_GREETING_NAME}){{0,2}}"
    rf"\s*[,!.:;\u2014\u2013-]+\s+"
)
# A sentence that is only a greeting, with an optional name and pleasantry.
_GREETING_ONLY = re.compile(
    rf"^(?i:{_GREETING_WORD})(?:\s*,?\s*{_GREETING_NAME}){{0,2}}"
    rf"\s*,?\s*(?i:{_GREETING_PLEASANTRY})?[!.?]*$"
)
_SELF_INTRO_VERB = re.compile(
    r"^(?i:i\s+am|i['\u2019]m|my\s+name\s+is|this\s+is)\b"
)
_IDENTITY_FILLER = re.compile(
    r"^(?:(?i:the|your|an?|just|only|really|actually|simply|here\s+as)\s+)*"
)
_IDENTITY_TOKEN = re.compile(r"^[^\s,.;:!?]+")
_PROPER_NAME = re.compile(r"^[A-Z][A-Za-z-]*$")
_IDENTITY_ROLES = frozenset(
    {"ai", "a.i.", "agent", "assistant", "bot", "chatbot", "machine", "robot", "shadow"}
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
    if thread.firstShadowMessage:
        body = prepare_first_message(
            body,
            disclosure=templates.render("first_message_disclosure", values),
            shadow_name=thread.shadowName,
            owner_name=thread.ownerDisplayName,
        )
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
    """Apply the disclosure and claim rules to a thread proposal's draft.

    The draft is not delivered yet: the Conversation Service safety-checks it
    when the owner sends it. It still opens a new thread, so it carries the
    first-message disclosure and the agent label the send path applies, and a
    claim to be the owner or a human is replaced before the owner sees it
    (FEAT-009, Screen 8).
    """
    values = {"shadowName": thread.shadowName, "ownerName": thread.ownerDisplayName}
    prepared = body.strip()
    if detect_identity_claim(prepared, owner_name=thread.ownerDisplayName):
        prepared = templates.render("safe_replacement", values)
    prepared = prepare_first_message(
        prepared,
        disclosure=templates.render("first_message_disclosure", values),
        shadow_name=thread.shadowName,
        owner_name=thread.ownerDisplayName,
    )
    return shorten_reply(prepared, settings.reply_max_length)


def prepare_first_message(
    body: str,
    *,
    disclosure: str,
    shadow_name: str,
    owner_name: str,
) -> str:
    """Return a first message with one disclosure opener and no repeated opener.

    The disclosure still opens the message (FEAT-009). A draft that already
    names the agent and the owner in its opening sentences keeps that opener
    instead of receiving a second identity line. Otherwise the versioned
    disclosure is prepended and a leading greeting or self-introduction is
    dropped, so the words after the disclosure start with content.
    """
    body = body.strip()
    if not body:
        return disclosure
    if body.startswith(disclosure):
        return body

    spans = _leading_sentence_spans(body, _DISCLOSURE_SENTENCES)
    opening = next(
        (
            index
            for index, (start, end) in enumerate(spans)
            if _discloses_agent_identity(body[start:end].strip(), owner_name=owner_name)
        ),
        None,
    )
    if opening is not None:
        if opening == 0:
            return body
        leading = [body[start:end].strip() for start, end in spans[:opening]]
        if all(_is_greeting_only(sentence) for sentence in leading):
            # The disclosure opens the message once the bare greeting is gone.
            return body[spans[opening][0] :].strip()
        return body

    content = _strip_leading_openers(
        body, shadow_name=shadow_name, owner_name=owner_name
    )
    if content:
        # Dropping a salutation can leave a lowercase opener; the sentence that
        # follows the disclosure still starts a sentence.
        content = content[0].upper() + content[1:]
    return f"{disclosure}\n\n{content}" if content else disclosure


def _discloses_agent_identity(sentence: str, *, owner_name: str) -> bool:
    """Return whether one sentence states that the speaker is an agent for the owner."""
    normalized = _normalize(sentence)
    if not normalized:
        return False
    if not re.search(rf"\b{_DISCLOSURE_SELF}\b", normalized):
        return False
    if not re.search(rf"\b{_DISCLOSURE_ROLE}\b", normalized):
        return False
    if any(re.search(pattern, normalized) for pattern in _AGENT_DENIALS):
        return False
    if _mentions_owner(normalized, owner_name):
        return True
    return bool(re.search(_OWNER_RELATION, normalized))


def _mentions_owner(normalized: str, owner_name: str) -> bool:
    """Return whether normalized text names the owner by any accepted variant."""
    names = "|".join(_owner_name_variants(_normalize_name(owner_name)))
    return bool(re.search(rf"(?:{names})\b", normalized))


def _leading_sentence_spans(text: str, limit: int) -> list[tuple[int, int]]:
    """Return the character spans of up to ``limit`` leading sentences."""
    spans: list[tuple[int, int]] = []
    start = 0
    for match in _SENTENCE_END.finditer(text):
        spans.append((start, match.end()))
        start = match.end()
        if len(spans) == limit:
            return spans
    if start < len(text):
        spans.append((start, len(text)))
    return spans


def _is_greeting_only(sentence: str) -> bool:
    """Return whether a sentence carries only a greeting, name, and pleasantry."""
    return bool(_GREETING_ONLY.match(sentence.strip()))


def _strip_leading_openers(body: str, *, shadow_name: str, owner_name: str) -> str:
    """Drop a bounded leading greeting or self-introduction from the body.

    At most two openers are removed, and only a salutation prefix or a sentence
    that is just an introduction. A sentence that carries content is kept, so
    normalization never rewrites what the agent is actually saying.
    """
    remaining = body.strip()
    for _ in range(2):
        if not remaining:
            break
        spans = _leading_sentence_spans(remaining, 1)
        if not spans:
            break
        start, end = spans[0]
        sentence = remaining[start:end].strip()
        if _is_greeting_only(sentence) or _is_self_introduction(
            sentence, shadow_name=shadow_name, owner_name=owner_name
        ):
            remaining = remaining[end:].strip()
            continue
        salutation = _SALUTATION.match(remaining)
        if salutation is not None and remaining[salutation.end() :].strip():
            remaining = remaining[salutation.end() :].strip()
            continue
        break
    return remaining


def _is_self_introduction(sentence: str, *, shadow_name: str, owner_name: str) -> bool:
    """Return whether a sentence only introduces the speaker as the agent.

    The check is deliberately narrow: it needs a first-person copula followed by
    the shadow's name, the owner's name, or an agent role. A sentence such as
    "I'm glad Dana could join" carries content and is never stripped.
    """
    text = sentence.strip()
    salutation = _SALUTATION.match(text)
    if salutation is not None:
        text = text[salutation.end() :].strip()
    verb = _SELF_INTRO_VERB.match(text)
    if verb is None:
        return False
    complement = _IDENTITY_FILLER.sub("", text[verb.end() :].lstrip())
    token = _IDENTITY_TOKEN.match(complement)
    if token is None:
        return False
    first = token.group(0)
    normalized = _normalize_name(first)
    if normalized in _IDENTITY_ROLES:
        return True
    shadow = _normalize_name(shadow_name)
    owner = _normalize_name(owner_name)
    if shadow and shadow.startswith(normalized):
        return True
    if owner and owner.startswith(normalized):
        return True
    rest = complement[len(first) :].lstrip()
    return bool(_PROPER_NAME.match(first)) and (
        not rest or rest[0] in ",.!?:;-"
    )


def detect_identity_claim(body: str, *, owner_name: str) -> bool:
    """Return whether a reply claims to be the owner or a human (FEAT-009).

    The rules are deterministic and case-insensitive: a first-person claim to
    be the owner or a human, or a denial that the speaker is an agent. A
    possessive self-description ("I'm Dana's shadow") is not a claim. The check
    runs on the generated reply before the first-message disclosure is added,
    so the disclosure itself is never treated as a claim.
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
