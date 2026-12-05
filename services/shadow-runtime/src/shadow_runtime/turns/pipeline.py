"""The fixed turn pipeline (C-003).

intake -> session load -> context assembly -> pinned-model generation ->
Pydantic validation -> output gates -> typed result -> session and idempotency
record. A repeated turn key returns the recorded result before any client call.
A failed gate ends the turn; it never falls through to the next stage.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Literal

from shadow_runtime import __version__
from shadow_runtime.clients import (
    ClientFailure,
    ConversationClient,
    MemoryClient,
    ModelGatewayClient,
    PolicyClient,
    SafetyClient,
)
from shadow_runtime.config import RuntimeCapability, Settings, installed_adk_version
from shadow_runtime.errors import ConfigurationError, ModelUnavailable
from shadow_runtime.models.capabilities import ConversationDraft
from shadow_runtime.models.entities import ThreadView
from shadow_runtime.models.turns import Handoff, Reply, TurnRequest, TurnResult, VersionStamps
from shadow_runtime.sessions.models import SessionStateError
from shadow_runtime.sessions.store import SessionStore
from shadow_runtime.telemetry.events import Telemetry
from shadow_runtime.turns.artifacts import PromptRegistry, TemplateStore, ToolCatalog
from shadow_runtime.turns.context import AssembledContext, assemble_context
from shadow_runtime.turns.gates import apply_output_gates
from shadow_runtime.turns.generation import generate
from shadow_runtime.turns.intake import check_intake
from shadow_runtime.turns.validation import response_model_for, validate_generation

logger = logging.getLogger("shadow_runtime.turns")


class TurnPipeline:
    """Run one turn end to end with every dependency injected."""

    def __init__(
        self,
        *,
        settings: Settings,
        conversation: ConversationClient,
        memory: MemoryClient,
        policy: PolicyClient,
        safety: SafetyClient,
        model_gateway: ModelGatewayClient,
        sessions: SessionStore,
        prompts: PromptRegistry,
        templates: TemplateStore,
        tool_catalog: ToolCatalog,
        telemetry: Telemetry,
    ) -> None:
        self.settings = settings
        self.conversation = conversation
        self.memory = memory
        self.policy = policy
        self.safety = safety
        self.model_gateway = model_gateway
        self.sessions = sessions
        self.prompts = prompts
        self.templates = templates
        self.tool_catalog = tool_catalog
        self.telemetry = telemetry

    async def run(self, request: TurnRequest) -> TurnResult:
        """Run one turn or return the result already recorded for its key."""
        try:
            recorded = await self.sessions.recorded_turn(request.idempotencyKey)
        except SessionStateError as exc:
            raise ConfigurationError("The recorded turn result cannot be read.") from exc
        if recorded is not None:
            logger.info("turn replayed", extra={"turnId": recorded.turnId})
            return recorded

        try:
            thread = await self.conversation.load_thread(request.threadId)
        except ClientFailure as exc:
            raise ModelUnavailable("The Conversation Service is unavailable.") from exc

        check_intake(request, thread)

        try:
            session = await self.sessions.load(request.threadId)
        except SessionStateError as exc:
            raise ConfigurationError("The session state cannot be read.") from exc

        capability = RuntimeCapability.CONVERSATION
        try:
            context = await assemble_context(
                request,
                thread,
                conversation=self.conversation,
                memory=self.memory,
                policy=self.policy,
                memory_limit=self.settings.context_memory_limit,
            )
        except ClientFailure as exc:
            raise ModelUnavailable("A required conversation dependency is unavailable.") from exc

        pin = self.settings.capability_pins.for_capability(capability)
        generation = await generate(
            context,
            capability=capability,
            pin=pin,
            settings=self.settings,
            prompts=self.prompts,
            templates=self.templates,
            model_gateway=self.model_gateway,
            telemetry=self.telemetry,
        )

        stamps = self._version_stamps(request, capability, generation.modelVersion)
        turn_id = uuid.uuid4().hex

        if generation.refused:
            result = _handoff_result(
                turn_id=turn_id,
                reason="model_refusal",
                confidence=0.0,
                stamps=stamps,
            )
        else:
            model = response_model_for(self.prompts, capability)
            draft = validate_generation(generation.text, model=model)
            if not isinstance(draft, ConversationDraft):
                raise ConfigurationError("The conversation prompt resolved another response model.")
            result = await self._result_from_draft(
                thread=thread,
                context=context,
                draft=draft,
                turn_id=turn_id,
                stamps=stamps,
            )

        try:
            session.record_turn(turn_id=turn_id, at=datetime.now(UTC), stamps=stamps)
            await self.sessions.record_turn(
                idempotency_key=request.idempotencyKey,
                session=session,
                result=result,
            )
        except SessionStateError as exc:
            raise ConfigurationError("The session state cannot be written.") from exc

        logger.info(
            "turn completed",
            extra={
                "turnId": turn_id,
                "resultType": result.resultType,
                "capability": capability.value,
                "degraded": context.degraded,
            },
        )
        return result

    async def _result_from_draft(
        self,
        *,
        thread: ThreadView,
        context: AssembledContext,
        draft: ConversationDraft,
        turn_id: str,
        stamps: VersionStamps,
    ) -> TurnResult:
        """Apply the policy, confidence, and output gates to a validated draft."""
        decision = context.policy_decision
        # A block decision carried in the request context never delivers a reply
        # that could act on the owner's behalf.
        if decision is not None and decision.decision == "block":
            return _handoff_result(
                turn_id=turn_id,
                reason="policy_blocked",
                confidence=draft.confidence,
                stamps=stamps,
            )

        if draft.confidence < self.settings.confidence_threshold:
            return _handoff_result(
                turn_id=turn_id,
                reason="low_confidence",
                confidence=draft.confidence,
                stamps=stamps,
            )

        gated = await apply_output_gates(
            draft,
            thread,
            templates=self.templates,
            safety=self.safety,
            settings=self.settings,
        )
        return TurnResult(
            turnId=turn_id,
            resultType="reply",
            reply=Reply(
                body=gated.body,
                intent=draft.intent,
                disclosureLabel=gated.disclosureLabel,
            ),
            confidence=draft.confidence,
            versionStamps=stamps,
        )

    def _version_stamps(
        self,
        request: TurnRequest,
        capability: RuntimeCapability,
        model_version: str,
    ) -> VersionStamps:
        return VersionStamps(
            runtimeVersion=__version__,
            adkVersion=installed_adk_version(),
            promptVersion=self.prompts.entry(capability).activeVersion,
            templateVersion=self.templates.active_version("message_label"),
            toolSchemaVersion=self.tool_catalog.schemaVersion,
            modelVersion=model_version,
            policyDecisionId=request.context.policyDecisionId or "none",
        )


def _handoff_result(
    *,
    turn_id: str,
    reason: Literal["low_confidence", "model_refusal", "policy_blocked", "owner_requested"],
    confidence: float,
    stamps: VersionStamps,
) -> TurnResult:
    return TurnResult(
        turnId=turn_id,
        resultType="handoff",
        handoff=Handoff(reason=reason, notifyOwner=True),
        confidence=confidence,
        versionStamps=stamps,
    )
