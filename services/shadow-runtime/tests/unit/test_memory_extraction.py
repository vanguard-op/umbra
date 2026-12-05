"""FEAT-002 memory extraction: candidates, confidence, dedupe, and "not saved"."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from shadow_runtime.memory import (
    NotSavedReason,
    extract_candidates,
    extraction_failed,
    normalize_statement,
)
from shadow_runtime.models.capabilities import MemoryExtractionDraft
from shadow_runtime.models.entities import ShadowMemory

CREATED_AT = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


def make_draft(*memories: dict) -> MemoryExtractionDraft:
    return MemoryExtractionDraft.model_validate({"memories": list(memories)})


def make_candidate(
    content: str,
    *,
    kind: str = "preference",
    confidence: float = 0.9,
    source: str = "msg_1",
) -> dict:
    return {
        "kind": kind,
        "content": content,
        "confidence": confidence,
        "sourceMessageId": source,
    }


def make_memory(content: str, *, status: str = "active", kind: str = "preference") -> ShadowMemory:
    return ShadowMemory(
        id="mem_1",
        shadowId="shadow_1",
        kind=kind,
        content=content,
        sourceThreadId="thread_1",
        confidence=0.9,
        status=status,
        createdAt=CREATED_AT,
        updatedAt=CREATED_AT,
    )


def extract(draft: MemoryExtractionDraft, *, existing=(), threshold: float = 0.5, limit: int = 20):
    return extract_candidates(
        draft=draft,
        thread_id="thread_1",
        message_id="msg_1",
        confidence_threshold=threshold,
        existing_memories=existing,
        limit=limit,
    )


def test_a_confident_draft_becomes_candidates_with_kind_statement_confidence_and_source():
    outcome = extract(
        make_draft(
            make_candidate("Prefers morning meetings.", kind="preference", confidence=0.94),
            make_candidate("Do not book before 9.", kind="boundary", confidence=0.88),
        )
    )

    assert outcome.saved is True
    assert outcome.not_saved is False
    assert outcome.reason is None
    assert [candidate.kind for candidate in outcome.candidates] == ["preference", "boundary"]
    assert outcome.candidates[0].content == "Prefers morning meetings."
    assert outcome.candidates[0].confidence == 0.94
    assert outcome.candidates[0].sourceThreadId == "thread_1"
    assert outcome.candidates[0].sourceMessageId == "msg_1"


def test_the_turn_supplies_the_source_so_the_model_cannot_misattribute_one():
    outcome = extract(make_draft(make_candidate("Likes tea.", source="msg_forged")))

    assert outcome.candidates[0].sourceThreadId == "thread_1"
    assert outcome.candidates[0].sourceMessageId == "msg_1"


def test_outer_whitespace_is_trimmed_but_the_owner_wording_is_kept():
    outcome = extract(make_draft(make_candidate("  Prefers morning meetings.  ")))

    assert outcome.candidates[0].content == "Prefers morning meetings."


def test_a_candidate_below_the_threshold_is_not_saved():
    outcome = extract(make_draft(make_candidate("Might like tea.", confidence=0.2)))

    assert outcome.not_saved is True
    assert outcome.candidates == []
    assert outcome.reason is NotSavedReason.LOW_CONFIDENCE


def test_a_candidate_exactly_at_the_threshold_is_saved():
    outcome = extract(make_draft(make_candidate("Likes tea.", confidence=0.5)))

    assert outcome.saved is True


def test_an_empty_draft_is_not_saved():
    outcome = extract(make_draft())

    assert outcome.not_saved is True
    assert outcome.reason is NotSavedReason.NOTHING_DURABLE


def test_a_statement_the_owner_already_holds_is_not_saved_again():
    outcome = extract(
        make_draft(make_candidate("Prefers morning meetings.")),
        existing=[make_memory("Prefers morning meetings.")],
    )

    assert outcome.not_saved is True
    assert outcome.reason is NotSavedReason.ALREADY_KNOWN


@pytest.mark.parametrize("status", ["proposed", "corrected"])
def test_proposed_and_corrected_statements_are_not_stored_again(status):
    outcome = extract(
        make_draft(make_candidate("Prefers morning meetings.")),
        existing=[make_memory("Prefers morning meetings.", status=status)],
    )

    assert outcome.not_saved is True
    assert outcome.reason is NotSavedReason.ALREADY_KNOWN


def test_a_deleted_statement_may_be_stated_and_saved_again():
    outcome = extract(
        make_draft(make_candidate("Prefers morning meetings.")),
        existing=[make_memory("Prefers morning meetings.", status="deleted")],
    )

    assert outcome.saved is True


def test_repeats_inside_one_draft_collapse_to_the_more_confident_candidate():
    outcome = extract(
        make_draft(
            make_candidate("Prefers morning meetings.", confidence=0.7),
            make_candidate("prefers morning meetings", confidence=0.92),
        )
    )

    assert len(outcome.candidates) == 1
    assert outcome.candidates[0].confidence == 0.92


def test_a_whitespace_only_statement_is_not_saved():
    outcome = extract(make_draft(make_candidate("   ")))

    assert outcome.not_saved is True
    assert outcome.reason is NotSavedReason.NOTHING_DURABLE


def test_a_mixed_drop_is_reported_as_nothing_durable():
    outcome = extract(
        make_draft(
            make_candidate("Might like tea.", confidence=0.1),
            make_candidate("Prefers morning meetings."),
        ),
        existing=[make_memory("Prefers morning meetings.")],
    )

    assert outcome.not_saved is True
    assert outcome.reason is NotSavedReason.NOTHING_DURABLE


def test_the_candidate_list_is_capped_by_the_limit():
    outcome = extract(
        make_draft(
            make_candidate("Likes tea."),
            make_candidate("Likes coffee."),
            make_candidate("Likes walks."),
        ),
        limit=2,
    )

    assert len(outcome.candidates) == 2


def test_extraction_failure_stores_nothing_and_reports_the_fallback():
    outcome = extraction_failed()

    assert outcome.not_saved is True
    assert outcome.candidates == []
    assert outcome.reason is NotSavedReason.EXTRACTION_FAILED


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("Prefers morning meetings.", "prefers morning meetings"),
        ("Prefers   morning meetings", "Prefers morning meetings."),
        ("Don't book before 9!", "dont book before 9"),
    ],
)
def test_normalize_statement_folds_case_whitespace_and_punctuation(left, right):
    assert normalize_statement(left) == normalize_statement(right)


def test_a_draft_round_trips_through_its_declared_json_shape():
    payload = json.dumps({"memories": [make_candidate("Likes tea.")]})
    draft = MemoryExtractionDraft.model_validate_json(payload)

    outcome = extract(draft)

    assert outcome.candidates[0].content == "Likes tea."
