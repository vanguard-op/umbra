"""Turn a validated extraction draft into C-003 memory candidates (FEAT-002).

An extraction turn produces candidates, never records: the Memory Service owns
the ``ShadowMemory`` record, its lifecycle, and the index, and the owner confirms a
candidate before it becomes active. This module applies the rules FEAT-002 places
between the model draft and that candidate list:

- keep only statements at or above the configured confidence threshold;
- drop a statement the owner already has active, proposed, or corrected, so the
  same thing is never stored twice;
- attach the source thread and the triggering message from the turn, not from the
  model, so a candidate cannot be attributed to a message it did not come from;
- return an explicit "not saved" outcome rather than inventing a memory when the
  turn yields nothing, so the caller can show the quiet note the feature declares.

Extraction failure is a first-class outcome here. A refused, timed-out, or
schema-invalid generation stores nothing and reports ``extraction_failed``; the
caller maps it to the fallback FEAT-002 states.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from shadow_runtime.models.capabilities import MemoryExtractionDraft
from shadow_runtime.models.entities import ShadowMemory
from shadow_runtime.models.turns import MemoryCandidate

# C-003 caps an extraction result at twenty candidates.
MAX_CANDIDATES = 20

# Statuses that still speak for an owner; a deleted memory is not a reason to
# refuse a fresh statement, and a corrected statement must not be resurrected as
# a new candidate.
_KNOWN_STATUSES = frozenset({"active", "proposed", "corrected"})

_PUNCTUATION = re.compile(r"[^\w\s]")


class NotSavedReason(StrEnum):
    """Why an extraction turn stored nothing (FEAT-002 fallback)."""

    NOTHING_DURABLE = "nothing_durable"
    LOW_CONFIDENCE = "low_confidence"
    ALREADY_KNOWN = "already_known"
    EXTRACTION_FAILED = "extraction_failed"


@dataclass(frozen=True)
class ExtractionOutcome:
    """The candidate memories one extraction turn produced, or why none were saved.

    ``saved`` is true only when at least one candidate survives validation.
    ``reason`` is set exactly when nothing survives, and is the signal the caller
    turns into the owner's quiet "not saved" note.
    """

    candidates: list[MemoryCandidate]
    reason: NotSavedReason | None

    @property
    def saved(self) -> bool:
        """Whether the turn produced at least one candidate."""
        return bool(self.candidates)

    @property
    def not_saved(self) -> bool:
        """Whether the turn stored nothing."""
        return not self.candidates


def extract_candidates(
    *,
    draft: MemoryExtractionDraft,
    thread_id: str,
    message_id: str,
    confidence_threshold: float,
    existing_memories: Iterable[ShadowMemory] = (),
    limit: int = MAX_CANDIDATES,
) -> ExtractionOutcome:
    """Validate and filter one extraction draft into candidate memories.

    The draft is already parsed against its Pydantic response model, so kind,
    confidence, and the source field are structurally valid. Content still needs
    trimming, and the turn's own ``thread_id`` and ``message_id`` are the only
    trustworthy source.
    """
    known = _known_statements(existing_memories)
    kept: dict[str, MemoryCandidate] = {}
    low_confidence = 0
    duplicates = 0
    invalid = 0

    for item in draft.memories:
        statement = item.content.strip()
        if not statement:
            invalid += 1
            continue
        if item.confidence < confidence_threshold:
            low_confidence += 1
            continue

        key = normalize_statement(statement)
        if key in known:
            duplicates += 1
            continue

        candidate = MemoryCandidate(
            kind=item.kind,
            content=statement,
            confidence=item.confidence,
            sourceThreadId=thread_id,
            sourceMessageId=message_id,
        )
        previous = kept.get(key)
        if previous is None or candidate.confidence > previous.confidence:
            kept[key] = candidate

    candidates = list(kept.values())[: max(limit, 0)]
    if candidates:
        return ExtractionOutcome(candidates=candidates, reason=None)

    total = len(draft.memories)
    if total == 0 or invalid == total:
        reason = NotSavedReason.NOTHING_DURABLE
    elif low_confidence == total:
        reason = NotSavedReason.LOW_CONFIDENCE
    elif duplicates == total:
        reason = NotSavedReason.ALREADY_KNOWN
    else:
        reason = NotSavedReason.NOTHING_DURABLE
    return ExtractionOutcome(candidates=[], reason=reason)


def extraction_failed() -> ExtractionOutcome:
    """Return the stored-nothing outcome for a failed extraction call (FEAT-002)."""
    return ExtractionOutcome(candidates=[], reason=NotSavedReason.EXTRACTION_FAILED)


def normalize_statement(content: str) -> str:
    """Fold case, whitespace, and punctuation so repeats are recognisable.

    This is a dedupe key, never the stored text: the owner's wording is preserved
    in ``MemoryCandidate.content``.
    """
    folded = content.casefold().replace("'", "")
    folded = _PUNCTUATION.sub(" ", folded)
    return " ".join(folded.split())


def _known_statements(memories: Iterable[ShadowMemory]) -> set[str]:
    """Return the normalized statements the owner already holds."""
    return {
        normalize_statement(memory.content)
        for memory in memories
        if memory.status in _KNOWN_STATUSES
    }
