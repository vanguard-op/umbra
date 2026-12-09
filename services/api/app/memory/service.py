"""Memory domain rules (C-001, C-005; FEAT-002, Screen 17).

A memory is proposed when the shadow extracts it and active after the owner
confirms it. The owner can add one directly, correct its statement, or delete it.
Deleting excludes the memory from retrieval immediately and removes its vector
from the index (NFR-032). Correcting an active statement keeps the prior text as
a ``corrected`` record and makes the new statement the active memory.

Extraction and the vector call are best-effort: a failed embedding or an
unavailable index never fails an owner's write and never suppresses a memory from
the relational store. Retrieval falls back to the most recently confirmed
memories, matching the degradation rule in ``docs/Umbra/nfr.md``.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy.exc import SQLAlchemyError

from app.errors import ProblemException
from app.memory.config import MemorySettings
from app.memory.embeddings import Embedder, EmbeddingUnavailable
from app.memory.index import IndexHit, MemoryIndex, MemoryIndexError
from app.memory.models import ShadowMemory
from app.memory.pagination import decode_cursor, encode_cursor
from app.memory.problem import MemoryProblem
from app.memory.repository import SqlMemoryRepository
from app.memory.schemas import (
    CreateShadowMemoryRequest,
    MemoryCandidate,
    MemoryRetrievalRequest,
    MemoryRetrievalResponse,
    RetrievedMemory,
    ShadowMemoryPage,
    ShadowMemoryRead,
    UpdateShadowMemoryRequest,
)
from app.memory.telemetry import emit_memory_corrected
from app.persistence.models import Shadow
from app.persistence.models._common import utcnow
from app.persistence.models.enums import MemoryKind, MemoryStatus

logger = logging.getLogger("app.memory")

_WORD = re.compile(r"[a-z0-9']+")
_NEGATIONS = frozenset(
    {
        "not",
        "no",
        "never",
        "nor",
        "avoid",
        "without",
        "cannot",
        "cant",
        "dont",
        "doesnt",
        "didnt",
        "isnt",
        "arent",
        "wont",
        "wouldnt",
        "shouldnt",
    }
)
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "been",
        "being",
        "but",
        "by",
        "did",
        "do",
        "does",
        "for",
        "from",
        "had",
        "has",
        "have",
        "he",
        "her",
        "hers",
        "him",
        "his",
        "i",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "me",
        "my",
        "of",
        "on",
        "or",
        "our",
        "ours",
        "she",
        "so",
        "that",
        "the",
        "their",
        "theirs",
        "them",
        "they",
        "this",
        "those",
        "to",
        "was",
        "we",
        "were",
        "what",
        "when",
        "which",
        "who",
        "with",
        "would",
        "you",
        "your",
        "yours",
    }
)


class ShadowLookup(Protocol):
    """The owner-to-shadow read the memory service needs.

    The shadow module owns its table; memory resolves the owner's shadow through
    this service boundary and never queries the ``shadows`` table itself.
    """

    async def get_for_owner(self, user_id: str) -> Shadow: ...


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _words(text: str) -> list[str]:
    return _WORD.findall(text.lower().replace("'", "").replace("\u2019", ""))


def _content_words(text: str) -> set[str]:
    return {
        word
        for word in _words(text)
        if len(word) > 1 and word not in _STOPWORDS and word not in _NEGATIONS
    }


def _has_negation(text: str) -> bool:
    return any(word in _NEGATIONS for word in _words(text))


def contradicts(left: str, right: str, *, overlap: float) -> bool:
    """Return whether two statements of one kind contradict each other.

    A contradiction is deterministic for the service: the statements share at
    least ``overlap`` of their normalized content vocabulary and exactly one of
    them is negated. Semantic contradiction beyond that is the extractor's
    judgment (FEAT-002 model behavior); this rule decides which confirmed memory
    survives when both reach the store.
    """
    left_words = _content_words(left)
    right_words = _content_words(right)
    if not left_words or not right_words:
        return False
    shared = len(left_words & right_words) / len(left_words | right_words)
    if shared < overlap:
        return False
    return _has_negation(left) != _has_negation(right)


def _read(memory: ShadowMemory) -> ShadowMemoryRead:
    return ShadowMemoryRead(
        id=memory.id,
        shadow_id=memory.shadow_id,
        kind=memory.kind,
        content=memory.content,
        source_thread_id=memory.source_thread_id,
        source_message_id=memory.source_message_id,
        confidence=memory.confidence,
        status=memory.status,
        created_at=_as_utc(memory.created_at),
        updated_at=_as_utc(memory.updated_at),
    )


class MemoryService:
    """Lifecycle, contradiction, and retrieval rules for owner memories."""

    def __init__(
        self,
        *,
        repository: SqlMemoryRepository,
        shadows: ShadowLookup,
        embedder: Embedder,
        index: MemoryIndex,
        settings: MemorySettings,
        commit: Callable[[], Awaitable[None]],
        clock: Callable[[], datetime] = utcnow,
    ) -> None:
        self._repository = repository
        self._shadows = shadows
        self._embedder = embedder
        self._index = index
        self._settings = settings
        self._commit = commit
        self._clock = clock

    async def _shadow_for(self, user_id: str) -> Shadow:
        return await self._shadows.get_for_owner(user_id)

    async def _embed(self, text: str) -> list[float] | None:
        try:
            return await self._embedder.embed(text)
        except EmbeddingUnavailable:
            # FEAT-002 fallback: the memory is stored, the turn retrieves recent
            # confirmed memories instead of vectors.
            logger.warning("embedding capability unavailable")
            return None

    async def _index_add(self, memory: ShadowMemory, vector: list[float] | None) -> None:
        if vector is None:
            return
        try:
            await self._index.upsert(
                memory_id=memory.id,
                shadow_id=memory.shadow_id,
                kind=memory.kind,
                vector=vector,
            )
        except MemoryIndexError:
            logger.warning("memory index write failed", extra={"memoryId": memory.id})

    async def _index_remove(self, memory_id: str) -> None:
        try:
            await self._index.remove(memory_id)
        except MemoryIndexError:
            # Retrieval filters on the relational status, so a failed index
            # removal cannot make a deleted memory citable. NFR-032 allows the
            # vector to be removed within seven days; a purge job retries it.
            logger.warning("memory index removal failed", extra={"memoryId": memory_id})

    async def _flag_contradictions(
        self, shadow_id: str, memory: ShadowMemory, *, now: datetime
    ) -> list[str]:
        """Flag older contradicting confirmed memories for the owner's review.

        The memory being confirmed is the newer confirmation, so it wins
        (FEAT-002). A flagged memory leaves retrieval immediately because its
        status becomes proposed, and it reappears in the owner's review list.
        """
        if memory.status != MemoryStatus.ACTIVE:
            return []
        flagged: list[str] = []
        others = await self._repository.list_active_same_kind(
            shadow_id, kind=memory.kind, exclude_id=memory.id
        )
        for other in others:
            if not contradicts(
                memory.content,
                other.content,
                overlap=self._settings.contradiction_overlap,
            ):
                continue
            other.status = MemoryStatus.PROPOSED
            other.updated_at = now
            flagged.append(other.id)
            logger.info(
                "memory flagged for review",
                extra={"memoryId": other.id, "kind": other.kind.value},
            )
        return flagged

    async def list_for_owner(
        self,
        user_id: str,
        *,
        kind: MemoryKind | None,
        status: MemoryStatus | None,
        cursor: str | None,
        limit: int,
    ) -> ShadowMemoryPage:
        shadow = await self._shadow_for(user_id)
        if cursor is not None:
            try:
                decode_cursor(cursor)
            except ValueError as exc:
                raise ProblemException(status=400, detail="The cursor is not valid.") from exc
        rows = await self._repository.list_for_shadow(
            shadow.id,
            status=status,
            kind=kind,
            cursor=cursor,
            limit=limit,
        )
        has_more = len(rows) > limit
        page_rows = rows[:limit]
        next_cursor = None
        if has_more and page_rows:
            next_cursor = encode_cursor(page_rows[-1].created_at, page_rows[-1].id)
        return ShadowMemoryPage(
            items=[_read(row) for row in page_rows],
            next_cursor=next_cursor,
        )

    async def create_for_owner(
        self, user_id: str, payload: CreateShadowMemoryRequest
    ) -> ShadowMemoryRead:
        shadow = await self._shadow_for(user_id)
        now = self._clock()
        vector = await self._embed(payload.content)
        memory = ShadowMemory(
            shadow_id=shadow.id,
            kind=payload.kind,
            content=payload.content,
            confidence=1.0,
            status=MemoryStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        await self._repository.add(memory)
        flagged = await self._flag_contradictions(shadow.id, memory, now=now)
        await self._commit()
        for memory_id in flagged:
            await self._index_remove(memory_id)
        await self._index_add(memory, vector)
        return _read(memory)

    @staticmethod
    def _apply_status(memory: ShadowMemory, status: MemoryStatus, *, now: datetime) -> bool:
        """Apply an owner-driven status change and report whether it activated."""
        if status == MemoryStatus.CORRECTED:
            raise ProblemException(
                status=409,
                detail="A corrected memory is set by the server when a statement changes.",
            )
        if status == memory.status:
            return False
        if status == MemoryStatus.DELETED:
            memory.status = MemoryStatus.DELETED
            memory.updated_at = now
            return False
        if status == MemoryStatus.ACTIVE and memory.status == MemoryStatus.PROPOSED:
            memory.status = MemoryStatus.ACTIVE
            memory.updated_at = now
            return True
        if status == MemoryStatus.PROPOSED:
            raise ProblemException(
                status=409, detail="A memory cannot return to the proposed state."
            )
        raise ProblemException(status=409, detail="The memory cannot move to that state.")

    async def update_for_owner(
        self,
        user_id: str,
        memory_id: str,
        payload: UpdateShadowMemoryRequest,
    ) -> ShadowMemoryRead:
        shadow = await self._shadow_for(user_id)
        now = self._clock()
        memory = await self._repository.get_for_shadow(shadow.id, memory_id)
        if memory is None:
            raise ProblemException(status=404, detail="The memory was not found.")
        if memory.status == MemoryStatus.DELETED:
            raise ProblemException(status=409, detail="The memory was deleted.")
        if memory.status == MemoryStatus.CORRECTED and (
            payload.content is not None or payload.status is not None
        ):
            raise ProblemException(
                status=409, detail="A corrected memory is a read-only prior statement."
            )

        result = memory
        index_add: ShadowMemory | None = None
        removals: list[str] = []
        activated = False
        corrected_kind: MemoryKind | None = None

        content_changed = payload.content is not None and payload.content != memory.content
        if content_changed:
            if memory.status == MemoryStatus.ACTIVE:
                # Keep the prior statement as a corrected record and make the
                # edited text the active memory (FEAT-002 acceptance criterion).
                edited = ShadowMemory(
                    shadow_id=memory.shadow_id,
                    kind=memory.kind,
                    content=payload.content,
                    confidence=1.0,
                    status=MemoryStatus.ACTIVE,
                    source_thread_id=memory.source_thread_id,
                    source_message_id=memory.source_message_id,
                    created_at=now,
                    updated_at=now,
                )
                memory.status = MemoryStatus.CORRECTED
                memory.updated_at = now
                await self._repository.add(edited)
                corrected_kind = edited.kind
                removals.append(memory.id)
                result = edited
                activated = True
                if payload.status is not None and payload.status != MemoryStatus.ACTIVE:
                    raise ProblemException(
                        status=409,
                        detail="A corrected statement is saved as active.",
                    )
            else:
                memory.content = payload.content
                memory.updated_at = now

        if payload.status is not None and result is memory:
            activated = self._apply_status(memory, payload.status, now=now) or activated
        if result.status == MemoryStatus.DELETED:
            removals.append(result.id)

        flagged: list[str] = []
        if activated:
            flagged = await self._flag_contradictions(shadow.id, result, now=now)
            index_add = result
        await self._commit()

        if corrected_kind is not None:
            # EVT-030: the correction is committed, so the event can fire; the
            # payload carries the kind only, never the statement (FEAT-002).
            emit_memory_corrected(user_id=user_id, kind=corrected_kind)

        for flagged_id in flagged:
            removals.append(flagged_id)
        for removal_id in dict.fromkeys(removals):
            await self._index_remove(removal_id)
        if index_add is not None:
            await self._index_add(index_add, await self._embed(index_add.content))
        return _read(result)

    async def delete_for_owner(self, user_id: str, memory_id: str) -> None:
        shadow = await self._shadow_for(user_id)
        now = self._clock()
        memory = await self._repository.get_for_shadow(shadow.id, memory_id)
        if memory is None:
            raise ProblemException(status=404, detail="The memory was not found.")
        if memory.status != MemoryStatus.DELETED:
            memory.status = MemoryStatus.DELETED
            memory.updated_at = now
            await self._commit()
        # C-001: the memory leaves retrieval immediately and the index at once;
        # whether or not the index write races, retrieval filters on the status.
        await self._index_remove(memory.id)

    async def record_candidates(
        self,
        *,
        shadow_id: str,
        candidates: Sequence[MemoryCandidate],
        source_thread_id: str | None = None,
    ) -> list[ShadowMemoryRead]:
        """Persist extracted candidates as proposed memories (C-003, FEAT-002).

        An empty extraction stores nothing; a duplicate of a memory that still
        exists is not proposed twice. The candidates are written as one unit
        through the service's bound commit, which is the caller's transaction
        when a conversation turn records the reply and its proposals together.
        """
        created: list[ShadowMemory] = []
        now = self._clock()
        for candidate in candidates:
            if not candidate.content.strip():
                continue
            if await self._repository.exists_non_deleted(shadow_id, candidate.content):
                continue
            memory = ShadowMemory(
                shadow_id=shadow_id,
                kind=candidate.kind,
                content=candidate.content,
                confidence=candidate.confidence,
                status=MemoryStatus.PROPOSED,
                source_thread_id=candidate.source_thread_id or source_thread_id,
                source_message_id=candidate.source_message_id,
                created_at=now,
                updated_at=now,
            )
            await self._repository.add(memory)
            created.append(memory)
        if created:
            await self._commit()
        return [_read(memory) for memory in created]

    async def retrieve(self, payload: MemoryRetrievalRequest) -> MemoryRetrievalResponse:
        """Return the active memories a turn may use, ranked by relevance (C-005)."""
        vector = await self._embed(payload.query)
        hits: list[IndexHit] = []
        if vector is not None:
            try:
                hits = await self._index.search(
                    shadow_id=payload.shadow_id,
                    vector=vector,
                    kinds=payload.kinds,
                    limit=payload.limit,
                )
            except MemoryIndexError:
                # NFR degradation: the vector index is unavailable, so retrieval
                # falls back to the most recently confirmed memories.
                logger.warning("memory index unavailable; using recent memories")

        try:
            ranked: list[tuple[ShadowMemory, float]] = []
            seen: set[str] = set()
            if hits:
                by_id = await self._repository.get_active_by_ids(
                    payload.shadow_id,
                    [hit.memory_id for hit in hits],
                    kinds=payload.kinds,
                )
                for hit in hits:
                    memory = by_id.get(hit.memory_id)
                    if memory is None or memory.id in seen:
                        continue
                    seen.add(memory.id)
                    ranked.append((memory, max(0.0, min(1.0, hit.similarity))))
            if len(ranked) < payload.limit:
                recent = await self._repository.list_active(
                    payload.shadow_id,
                    kinds=payload.kinds,
                    limit=payload.limit - len(ranked),
                    exclude_ids=list(seen),
                )
                ranked.extend((memory, 0.0) for memory in recent)
        except SQLAlchemyError as exc:
            raise MemoryProblem.dependency_unavailable() from exc

        return MemoryRetrievalResponse(
            memories=[
                RetrievedMemory(memory=_read(memory), relevance=relevance)
                for memory, relevance in ranked
            ]
        )
