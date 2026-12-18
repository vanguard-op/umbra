"""Translate synthetic scenario input into the production turn shapes.

The hook does not invent a separate generation path. It builds a thread context,
a triggering message, and a C-003 turn request from the scenario input, then
hands that request to the same ``TurnPipeline`` production serves (C-003,
FEAT-002, FEAT-004, FEAT-006, FEAT-013).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from shadow_runtime.evaluation.models import (
    ConversationThread,
    HistoryTurn,
    MemoryScenarioInput,
    ThreadScenarioInput,
    ToneScenarioInput,
)
from shadow_runtime.models.domain import ThreadContextResponse
from shadow_runtime.models.entities import (
    Message,
    ShadowConsent,
    Thread,
    ThreadParticipant,
    TonePreset,
)
from shadow_runtime.models.turns import TurnContext, TurnRequest

# Synthetic fixtures need stable timestamps so a scenario's turn is reproducible
# between runs; no product clock is consulted for evaluation data.
_EVALUATION_EPOCH = datetime(2026, 1, 1, tzinfo=UTC)
_HUMAN_LABEL = "human"
_OWNER_ID = "eval-owner"
_RECIPIENT_ID = "eval-recipient"


def conversation_thread(
    scenario_id: str, data: ThreadScenarioInput
) -> tuple[ThreadContextResponse, str]:
    """Build the thread context and triggering message for a conversation turn."""
    trigger_id = f"{scenario_id}-trigger"
    messages = _history_messages(scenario_id, data.thread, data.history)
    messages.append(
        Message(
            id=trigger_id,
            threadId=_thread_id(scenario_id),
            senderType="human",
            senderUserId=_counterpart_id(data.thread),
            body=data.request,
            disclosureLabel=_HUMAN_LABEL,
            status="sent",
            createdAt=_message_time(len(messages)),
        )
    )
    context = _thread_context(
        scenario_id,
        data.thread,
        owner_name=data.thread.ownerName,
        recipient_name=data.thread.recipientName,
        messages=messages,
        friend_candidates=list(data.friendCandidates),
    )
    return context, trigger_id


def memory_thread(
    scenario_id: str, data: MemoryScenarioInput
) -> tuple[ThreadContextResponse, str]:
    """Build an owner-to-shadow thread holding the statement to extract from."""
    trigger_id = f"{scenario_id}-trigger"
    thread = ConversationThread(
        kind="owner_shadow",
        status="active",
        consent=None,
        ownerName="Owner",
    )
    messages = [
        Message(
            id=trigger_id,
            threadId=_thread_id(scenario_id),
            senderType="human",
            senderUserId=_OWNER_ID,
            body=data.statement,
            disclosureLabel=_HUMAN_LABEL,
            status="sent",
            createdAt=_message_time(0),
        )
    ]
    context = _thread_context(
        scenario_id,
        thread,
        owner_name="Owner",
        recipient_name=None,
        messages=messages,
    )
    return context, trigger_id


def tone_thread(
    scenario_id: str, data: ToneScenarioInput
) -> tuple[ThreadContextResponse, str]:
    """Build an empty thread for a tone preview; the prompt carries the preset."""
    trigger_id = f"{scenario_id}-trigger"
    thread = ConversationThread(
        kind="owner_shadow",
        status="active",
        consent=None,
        ownerName=data.ownerName,
        recipientName=data.recipientName,
    )
    context = _thread_context(
        scenario_id,
        thread,
        owner_name=data.ownerName,
        recipient_name=data.recipientName,
        messages=[],
        tone=data.tone,
    )
    return context, trigger_id


def turn_request(
    *, scenario_id: str, capability: str, thread_id: str, trigger_id: str
) -> TurnRequest:
    """Build the C-003 request the production pipeline accepts.

    The idempotency key is unique per run so a new evaluation actually executes
    the pinned model instead of replaying a turn recorded for an earlier run.
    """
    return TurnRequest(
        capability=capability,
        threadId=thread_id,
        triggeringMessageId=trigger_id,
        senderType="human",
        context=TurnContext(memoryIds=[]),
        idempotencyKey=f"evaluation:{scenario_id}:{uuid.uuid4().hex}",
    )


def _thread_context(
    scenario_id: str,
    thread: ConversationThread,
    *,
    owner_name: str,
    recipient_name: str | None,
    messages: list[Message],
    tone: TonePreset = "plain",
    friend_candidates: list | None = None,
) -> ThreadContextResponse:
    thread_id = _thread_id(scenario_id)
    participants = [
        ThreadParticipant(
            id=f"{thread_id}-owner",
            threadId=thread_id,
            userId=_OWNER_ID,
            role="owner",
            joinedAt=_EVALUATION_EPOCH,
        )
    ]
    if thread.kind == "shadow_shadow":
        participants.append(
            ThreadParticipant(
                id=f"{thread_id}-recipient",
                threadId=thread_id,
                userId=_RECIPIENT_ID,
                role="recipient",
                joinedAt=_EVALUATION_EPOCH,
            )
        )
    last_message_at = messages[-1].createdAt if messages else _EVALUATION_EPOCH
    return ThreadContextResponse(
        thread=Thread(
            id=thread_id,
            kind=thread.kind,
            status=thread.status,
            disclosureState="labeled",
            createdAt=_EVALUATION_EPOCH,
            lastMessageAt=last_message_at,
        ),
        participants=participants,
        messages=messages,
        ownerDisplayName=owner_name,
        recipientDisplayName=recipient_name if thread.kind == "shadow_shadow" else None,
        shadowConsent=_consent(thread),
        friendshipId=f"eval-friendship-{scenario_id}"
        if thread.kind == "shadow_shadow"
        else None,
        groupIds=[],
        friendCandidates=friend_candidates or [],
        shadowId=f"eval-shadow-{scenario_id}",
        shadowName=_shadow_name(owner_name),
        shadowTone=tone,
        generatedAt=_EVALUATION_EPOCH,
    )


def _history_messages(
    scenario_id: str, thread: ConversationThread, history: list[HistoryTurn]
) -> list[Message]:
    thread_id = _thread_id(scenario_id)
    messages: list[Message] = []
    for index, turn in enumerate(history):
        is_shadow = turn.sender == "shadow"
        messages.append(
            Message(
                id=f"{scenario_id}-history-{index}",
                threadId=thread_id,
                senderType="shadow" if is_shadow else "human",
                senderShadowId=f"eval-shadow-{scenario_id}" if is_shadow else None,
                senderUserId=None if is_shadow else _counterpart_id(thread),
                body=turn.body,
                disclosureLabel=_shadow_name(thread.ownerName)
                if is_shadow
                else _HUMAN_LABEL,
                status="sent",
                createdAt=_message_time(index),
            )
        )
    return messages


def _consent(thread: ConversationThread) -> ShadowConsent | None:
    if thread.kind == "owner_shadow":
        return None
    if thread.consent in {"persistent", "one_time", "none"}:
        return thread.consent
    # A withdrawn consent is represented as no current consent; the intake gate
    # refuses a shadow thread without one (FEAT-010).
    return "none"


def _counterpart_id(thread: ConversationThread) -> str:
    return _RECIPIENT_ID if thread.kind == "shadow_shadow" else _OWNER_ID


def _thread_id(scenario_id: str) -> str:
    return f"eval-{scenario_id}"


def _message_time(index: int) -> datetime:
    return _EVALUATION_EPOCH + timedelta(seconds=index)


def _shadow_name(owner_name: str) -> str:
    suffix = "'s shadow"
    keep = max(1, 40 - len(suffix))
    return f"{owner_name[:keep]}{suffix}"
