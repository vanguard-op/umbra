"""The owner-shadow harness turn (FEAT-004, C-003 revision 10, Flow 12).

An owner-shadow turn is an agent loop, not one model call. The model classifies
the owner's message, may search the current session or read a dispatched
thread's state through the catalog tools, and settles on one output: a reply or
one dispatch proposal. The loop runs each step through the ADK agent and feeds
tool results back as data, so the turn is never a single model call.

Two guarantees are the runtime's, not the model's: a friend with an open thread
or a pending dispatch never produces a second proposal, and a proposal never
creates or sends anything. The Conversation Service performs a dispatch only
after the owner confirms the proposal (C-003 revision 10, C-001 revision 22).

The C-004 boundary carries text input only, so the model asks for a tool inside
its structured output. The runtime validates that request against the catalog
before it runs anything, and an unknown tool, an unlisted friend, or output
outside the declared shape fails the turn rather than being repaired.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from shadow_runtime.agents import Generation
from shadow_runtime.config import Settings
from shadow_runtime.errors import ModelUnavailable
from shadow_runtime.models.capabilities import ConversationDraft, ThreadProposalDraft
from shadow_runtime.models.entities import FriendCandidate
from shadow_runtime.telemetry.logging import current_correlation_id
from shadow_runtime.tools.errors import ToolCallRejected
from shadow_runtime.tools.harness import HarnessToolbox, HarnessToolCall, HarnessToolResult
from shadow_runtime.turns.context import AssembledContext

logger = logging.getLogger("shadow_runtime.turns.harness")

Classification = Literal["answer", "clarify", "memory", "dispatch"]

CONVERSATION_EVENT_INTENT_CLASSIFIED = "intent_classified"
CONVERSATION_EVENT_SESSION_SEARCHED = "session_searched"
CONVERSATION_EVENT_DISPATCH_PROPOSED = "dispatch_proposed"


class HarnessToolRequest(BaseModel):
    """One tool request the model returned inside its output."""

    model_config = ConfigDict(extra="forbid")

    tool: str = Field(min_length=1, max_length=64)
    arguments: dict[str, Any] = Field(default_factory=dict)


class HarnessDraft(BaseModel):
    """One step of the harness output: a tool request or a final result.

    A final result carries the classification the owner-shadow turn reports and
    either a reply body or one thread proposal. The shape mirrors the active
    conversation prompt and converts to the C-003 ``ConversationDraft`` before
    the turn uses it.
    """

    model_config = ConfigDict(extra="forbid")

    body: str | None = Field(default=None, min_length=1, max_length=4000)
    intent: Literal["question", "proposal", "confirmation", "handoff"] | None = None
    classification: Classification | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    threadProposal: ThreadProposalDraft | None = None
    toolCall: HarnessToolRequest | None = None

    @model_validator(mode="after")
    def _one_step_shape(self) -> HarnessDraft:
        """Require a tool request alone or one classified final result."""
        if self.toolCall is not None:
            if self.body is not None or self.threadProposal is not None or self.intent is not None:
                raise ValueError("a tool request carries no reply")
            return self
        if self.intent is None or self.confidence is None:
            raise ValueError("a final result carries its intent and confidence")
        if self.threadProposal is not None:
            if self.intent != "proposal":
                raise ValueError("a thread proposal carries the proposal intent")
            if self.body is not None:
                raise ValueError("a thread proposal carries a draft instead of a reply body")
            if self.classification not in (None, "dispatch"):
                raise ValueError("a thread proposal carries the dispatch classification")
            return self
        if self.body is None:
            raise ValueError("a reply carries its body")
        if self.classification == "dispatch":
            raise ValueError("a dispatch carries a thread proposal")
        if self.classification == "clarify" and self.intent != "question":
            raise ValueError("a clarification asks one question")
        return self

    def resolved_classification(self) -> Classification:
        """Return the classification the turn reports for this step."""
        if self.toolCall is not None:  # pragma: no cover - the loop checks first
            raise ModelUnavailable("A tool request carries no classification.")
        if self.threadProposal is not None:
            return "dispatch"
        if self.classification is not None:
            return self.classification
        return "clarify" if self.intent == "question" else "answer"

    def to_conversation_draft(self) -> ConversationDraft:
        """Convert the final step into the C-003 conversation shape."""
        return ConversationDraft.model_validate(
            {
                "body": self.body,
                "intent": self.intent,
                "confidence": self.confidence,
                "threadProposal": (
                    None
                    if self.threadProposal is None
                    else self.threadProposal.model_dump(mode="json")
                ),
            }
        )


@dataclass(frozen=True)
class HarnessOutcome:
    """What one harness turn settled on."""

    generation: Generation
    draft: ConversationDraft | None = None
    classification: Classification | None = None
    tool_calls: tuple[str, ...] = ()

    @property
    def refused(self) -> bool:
        """Report whether the model refused the turn."""
        return self.draft is None


class HarnessEvents:
    """Emit the FEAT-004 session events without owner content.

    The payloads carry the classification outcome, the search result count, and
    the consent state the proposal was read with; never message text, memory
    content, or a draft body (``docs/Umbra/analytics.md``).
    """

    def intent_classified(self, outcome: Classification) -> None:
        """Emit ``intent_classified`` for the settled classification (EVT-050)."""
        self._emit(
            CONVERSATION_EVENT_INTENT_CLASSIFIED,
            {"outcome": outcome},
        )

    def session_searched(self, result_count: int) -> None:
        """Emit ``session_searched`` for one harness search (EVT-046)."""
        self._emit(
            CONVERSATION_EVENT_SESSION_SEARCHED,
            {"resultCount": result_count},
        )

    def dispatch_proposed(self, shadow_consent: str) -> None:
        """Emit ``dispatch_proposed`` when the proposal is shown (EVT-040)."""
        self._emit(
            CONVERSATION_EVENT_DISPATCH_PROPOSED,
            {"shadowConsent": shadow_consent},
        )

    @staticmethod
    def _emit(event: str, fields: dict[str, object]) -> None:
        payload: dict[str, object] = {
            "event": event,
            **fields,
            "correlationId": current_correlation_id(),
        }
        logger.info(event, extra=payload)


GenerateStep = Callable[[AssembledContext], Awaitable[Generation]]


class HarnessSession:
    """Run one owner-shadow turn as a bounded tool loop."""

    def __init__(
        self,
        *,
        toolbox: HarnessToolbox,
        settings: Settings,
        events: HarnessEvents | None = None,
    ) -> None:
        self.toolbox = toolbox
        self.max_steps = settings.harness_max_steps
        self.events = events or HarnessEvents()

    async def run(
        self, context: AssembledContext, *, generate_step: GenerateStep
    ) -> HarnessOutcome:
        """Classify, search, and settle on a reply or one dispatch proposal."""
        results: list[str] = []
        calls: list[str] = []
        dedupe_fed = False
        repaired = False
        for _step in range(self.max_steps):
            generation = await generate_step(context.with_harness_data(*results))
            if generation.refused:
                return HarnessOutcome(generation=generation)
            try:
                draft = parse_harness_output(generation.text)
            except HarnessShapeError as exc:
                # One corrective step: the same request with the previous output
                # to convert. A second shape failure still fails the turn.
                if repaired:
                    raise ModelUnavailable(
                        "The model returned output outside its declared shape."
                    ) from exc
                repaired = True
                results.append(repair_note(exc.text))
                continue

            if draft.toolCall is not None:
                calls.append(draft.toolCall.tool)
                result = await self._run_tool(context, draft.toolCall)
                results.append(format_tool_result(result))
                continue

            final = draft.to_conversation_draft()
            classification = draft.resolved_classification()
            if classification == "dispatch":
                candidate = _candidate_for(context, final)
                if candidate is None:
                    raise ModelUnavailable("The model proposed a friend the context did not list.")
                if _has_existing_thread(candidate):
                    if dedupe_fed:
                        raise ModelUnavailable(
                            "The model proposed a second thread for a friend who already has one."
                        )
                    results.append(format_thread_state(candidate))
                    dedupe_fed = True
                    continue
            self.events.intent_classified(classification)
            return HarnessOutcome(
                generation=generation,
                draft=final,
                classification=classification,
                tool_calls=tuple(calls),
            )
        raise ModelUnavailable("The harness did not settle inside its step budget.")

    async def _run_tool(
        self, context: AssembledContext, request: HarnessToolRequest
    ) -> HarnessToolResult:
        """Validate and run one tool request against the catalog."""
        try:
            result = await self.toolbox.execute(
                HarnessToolCall(tool=request.tool, arguments=request.arguments),
                thread=context.thread,
            )
        except ToolCallRejected as exc:
            raise ModelUnavailable("The model requested a tool the catalog did not admit.") from exc
        if result.tool == "search_session_messages":
            result_count = int(result.data.get("resultCount", 0))
            self.events.session_searched(result_count)
        return result


class HarnessShapeError(Exception):
    """The model's step was not the declared JSON object."""

    def __init__(self, text: str, error: ValidationError) -> None:
        super().__init__("The model returned output outside its declared shape.")
        self.text = text
        self.error = error


_REPAIR_LEAD = (
    "Your previous response was not the required JSON object. Return the same "
    "step as one JSON object and nothing else. Start with { and end with }."
)
_REPAIR_LIMIT = 1200


def _strip_fence(text: str) -> str:
    """Remove one markdown code fence around a JSON object, if present."""
    cleaned = text.strip()
    if not cleaned.startswith("```"):
        return cleaned
    lines = cleaned.splitlines()
    if len(lines) < 2:
        return cleaned
    body = lines[1:]
    if body and body[-1].strip().startswith("```"):
        body = body[:-1]
    return "\n".join(body).strip()


def repair_note(previous: str) -> str:
    """Return the data item that asks for the same step as valid JSON."""
    return f"{_REPAIR_LEAD} Previous response (data): {previous[:_REPAIR_LIMIT]}"


def parse_harness_output(text: str) -> HarnessDraft:
    """Parse one harness step; output outside the declared shape needs repair."""
    cleaned = _strip_fence(text)
    try:
        return HarnessDraft.model_validate_json(cleaned)
    except ValidationError as exc:
        # Diagnostics stay in the log: the owner never sees a shape or a field.
        logger.warning(
            "harness output rejected: %s | text=%r",
            exc.errors()[:2],
            text[:400],
        )
        raise HarnessShapeError(text, exc) from exc


def format_tool_result(result: HarnessToolResult) -> str:
    """Render a tool result as one data item the model may read."""
    return (
        f"Tool result ({result.tool}) (data): "
        + json.dumps(result.model_dump(mode="json"), ensure_ascii=False)
    )


def format_thread_state(candidate: FriendCandidate) -> str:
    """Render a friend's existing thread state as one data item for dedupe."""
    payload = {
        "friendshipId": candidate.friendshipId,
        "recipientUserId": candidate.recipientUserId,
        "recipientDisplayName": candidate.recipientDisplayName,
        "openThreadId": candidate.openThreadId,
        "openThreadStatus": candidate.openThreadStatus,
        "openThreadLastMessageAt": (
            None
            if candidate.openThreadLastMessageAt is None
            else candidate.openThreadLastMessageAt.isoformat()
        ),
        "pendingProposalId": candidate.pendingProposalId,
    }
    return "Friend thread state (data): " + json.dumps(payload, ensure_ascii=False)


def _candidate_for(
    context: AssembledContext, draft: ConversationDraft
) -> FriendCandidate | None:
    """Return the listed candidate the draft's proposal names, or ``None``."""
    if draft.threadProposal is None:
        return None
    for candidate in context.thread.friendCandidates:
        if candidate.recipientUserId == draft.threadProposal.recipientUserId:
            return candidate
    return None


def _has_existing_thread(candidate: FriendCandidate) -> bool:
    """Report a friend who already has an open thread or a pending dispatch."""
    return candidate.openThreadId is not None or candidate.pendingProposalId is not None


__all__ = [
    "Classification",
    "HarnessDraft",
    "HarnessEvents",
    "HarnessOutcome",
    "HarnessSession",
    "HarnessToolRequest",
    "format_thread_state",
    "format_tool_result",
    "parse_harness_output",
]
