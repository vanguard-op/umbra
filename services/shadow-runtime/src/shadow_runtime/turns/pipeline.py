"""The fixed turn pipeline (C-003 revision 1).

intake -> session load -> context assembly -> pinned-model generation ->
Pydantic validation -> capability result -> output gates -> typed result ->
session and idempotency record. A repeated turn key returns the recorded result
before any client call. A failed gate ends the turn; it never falls through to
the next stage.

An owner statement on an owner-shadow thread also runs memory extraction in the
same turn, so the reply carries the outcome and any candidates the extraction
produced (FEAT-002, C-003 revision 4).
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from google.adk.sessions import BaseSessionService, InMemorySessionService

from shadow_runtime import __version__
from shadow_runtime.agents import RedisAgentSessionService
from shadow_runtime.clients import (
    ClientFailure,
    ConversationClient,
    MalformedUpstream,
    MemoryClient,
    ModelGatewayClient,
    PolicyClient,
    SafetyClient,
    ServiceUnavailable,
    UpstreamRejected,
)
from shadow_runtime.config import (
    GenerationPin,
    RuntimeCapability,
    Settings,
    installed_adk_version,
)
from shadow_runtime.errors import (
    ConfigurationError,
    DependencyUnavailable,
    ModelUnavailable,
    RateLimited,
)
from shadow_runtime.memory import extract_candidates, extraction_failed
from shadow_runtime.models.capabilities import (
    ActionPlanDraft,
    ConversationDraft,
    MemoryExtractionDraft,
    ToneDraft,
)
from shadow_runtime.models.domain import ThreadContextRequest
from shadow_runtime.models.turns import (
    ActionProposal,
    Handoff,
    MemoryCandidate,
    Reply,
    ThreadProposal,
    TonePreviewVoice,
    TurnRequest,
    TurnResult,
    VersionStamps,
)
from shadow_runtime.planning import (
    HandoffDecision,
    PlanningContext,
    conversation_handoff,
    model_refusal,
    plan_action,
)
from shadow_runtime.planning.repair import validate_action_plan
from shadow_runtime.sessions.models import SessionStateError
from shadow_runtime.sessions.store import SessionStore
from shadow_runtime.telemetry.events import Telemetry
from shadow_runtime.tools import (
    HarnessToolbox,
    OrchestrationCatalog,
    ToolCatalog,
    ToolDispatcher,
    load_orchestration_catalog,
)
from shadow_runtime.turns.artifacts import PromptRegistry, TemplateStore
from shadow_runtime.turns.context import (
    AssembledContext,
    assemble_context,
    assemble_thread_view,
    preview_context,
    resolve_capability,
)
from shadow_runtime.turns.gates import (
    apply_output_gates,
    prepare_proposal_draft,
    shorten_reply,
)
from shadow_runtime.turns.generation import Generation, generate, prompt_variant
from shadow_runtime.turns.harness import HarnessEvents, HarnessSession
from shadow_runtime.turns.intake import check_intake
from shadow_runtime.turns.memory_outcome import extract_for_reply
from shadow_runtime.turns.proposals import plan_thread_proposal
from shadow_runtime.turns.validation import response_model_for, validate_generation

logger = logging.getLogger("shadow_runtime.turns")


@dataclass
class _Outcome:
    """The populated field of one typed result before stamps are attached."""

    result_type: Literal[
        "reply", "memory_candidates", "action_proposal", "thread_proposal", "handoff"
    ]
    confidence: float
    reply: Reply | None = None
    memory_candidates: list[MemoryCandidate] | None = None
    action_proposal: ActionProposal | None = None
    thread_proposal: ThreadProposal | None = None
    handoff: Handoff | None = None
    policy_decision_id: str | None = None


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
        agent_sessions: BaseSessionService | None = None,
    ) -> None:
        self.settings = settings
        self.conversation = conversation
        self.harness_catalog: OrchestrationCatalog = load_orchestration_catalog(
            settings.harness_catalog_path
        )
        self.harness = HarnessToolbox(
            self.harness_catalog,
            conversation,
            search_limit=settings.harness_search_limit,
        )
        self.harness_events = HarnessEvents()
        self.memory = memory
        self.policy = policy
        self.safety = safety
        self.model_gateway = model_gateway
        self.sessions = sessions
        self.prompts = prompts
        self.templates = templates
        self.tool_catalog = tool_catalog
        self.tools = ToolDispatcher(tool_catalog)
        self.telemetry = telemetry
        self.agent_sessions = agent_sessions or RedisAgentSessionService(
            sessions.redis, ttl_seconds=settings.session_ttl_seconds
        )

    async def run(self, request: TurnRequest) -> TurnResult:
        """Run one turn or return the result already recorded for its key.

        A tone preview carries its voice instead of a thread; it runs the tone
        capability with no context read and records no turn (FEAT-013).
        """
        if request.voice is not None:
            return await self._run_preview(request.voice)

        try:
            recorded = await self.sessions.recorded_turn(request.idempotencyKey)
        except SessionStateError as exc:
            raise ConfigurationError("The recorded turn result cannot be read.") from exc
        if recorded is not None:
            logger.info("turn replayed", extra={"turnId": recorded.turnId})
            return recorded

        capability = resolve_capability(request)

        try:
            thread_context = await self.conversation.fetch_thread_context(
                ThreadContextRequest(
                    threadId=request.threadId,
                    messageLimit=max(self.settings.context_fetch_messages, 1),
                )
            )
        except UpstreamRejected as exc:
            raise _dependency_failure(exc, "The Conversation Service rejected the turn.") from exc
        except MalformedUpstream as exc:
            # C-005 revision 1 carries the disclosure context; a response that
            # omits a required field cannot label the owner truthfully, so it
            # fails as a configuration error rather than a generic outage.
            raise ConfigurationError(
                "The thread context does not match the C-005 shape."
            ) from exc
        except ServiceUnavailable as exc:
            raise DependencyUnavailable("The Conversation Service is unavailable.") from exc
        except ClientFailure as exc:  # pragma: no cover - defensive
            raise DependencyUnavailable("The Conversation Service is unavailable.") from exc

        thread = assemble_thread_view(thread_context)
        check_intake(request, thread)

        try:
            session = await self.sessions.load(request.threadId)
        except SessionStateError as exc:
            raise ConfigurationError("The session state cannot be read.") from exc

        context = await assemble_context(
            request,
            thread,
            memory=self.memory,
            memory_limit=self.settings.context_memory_limit,
            recent_limit=self.settings.context_message_limit,
            char_budget=self.settings.context_char_budget,
            summary_char_limit=self.settings.context_summary_char_limit,
        )

        pin = self.settings.capability_pins.for_capability(capability)
        if (
            capability is RuntimeCapability.CONVERSATION
            and context.thread.thread.kind == "owner_shadow"
        ):
            # The owner-shadow session runs as an agent harness with tools; a
            # friend thread keeps the single reply turn (C-003 revision 10).
            outcome, generation = await self._harness_outcome(
                request, context, capability=capability, pin=pin
            )
        else:
            generation = await generate(
                context,
                capability=capability,
                pin=pin,
                settings=self.settings,
                prompts=self.prompts,
                model_gateway=self.model_gateway,
                telemetry=self.telemetry,
                agent_sessions=self.agent_sessions,
            )
            outcome = await self._build_outcome(
                request=request,
                context=context,
                generation=generation,
                capability=capability,
            )
        stamps = self._version_stamps(
            request,
            context,
            capability,
            generation.modelVersion,
            outcome.policy_decision_id,
        )
        turn_id = uuid.uuid4().hex
        result = TurnResult(
            turnId=turn_id,
            resultType=outcome.result_type,
            reply=outcome.reply,
            memoryCandidates=outcome.memory_candidates,
            actionProposal=outcome.action_proposal,
            threadProposal=outcome.thread_proposal,
            handoff=outcome.handoff,
            confidence=outcome.confidence,
            versionStamps=stamps,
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

    async def _run_preview(self, voice: TonePreviewVoice) -> TurnResult:
        """Generate one sample reply for a voice choice (FEAT-013).

        A preview reads no thread, memory, policy, or safety context and writes
        no session, idempotency, or domain record. Its ADK session is in-memory
        and discarded with the request, so two previews never share state.
        """
        capability = RuntimeCapability.TONE
        pin = self.settings.capability_pins.for_capability(capability)
        generation = await generate(
            preview_context(voice),
            capability=capability,
            pin=pin,
            settings=self.settings,
            prompts=self.prompts,
            model_gateway=self.model_gateway,
            telemetry=self.telemetry,
            agent_sessions=InMemorySessionService(),
        )
        if generation.refused:
            raise ModelUnavailable("The model refused to produce the preview.")
        model = response_model_for(self.prompts, capability)
        draft = validate_generation(generation.text, model=model)
        if not isinstance(draft, ToneDraft):
            raise ConfigurationError("The tone prompt resolved another response model.")
        body = shorten_reply(draft.body.strip(), self.settings.reply_max_length)
        if not body:
            raise ModelUnavailable("The model returned an empty preview.")
        stamps = VersionStamps(
            runtimeVersion=__version__,
            adkVersion=installed_adk_version(),
            promptVersion=self.prompts.entry(capability).activeVersion,
            templateVersion=self.templates.active_version("message_label"),
            toolSchemaVersion=self.tool_catalog.schemaVersion,
            modelVersion=generation.modelVersion,
        )
        return TurnResult(
            turnId=uuid.uuid4().hex,
            resultType="reply",
            reply=Reply(
                body=body,
                intent="proposal",
                # Transport-only: the C-001 preview response reads the body and
                # the model version, never a delivered message or label.
                disclosureLabel="tone preview",
            ),
            confidence=draft.confidence,
            versionStamps=stamps,
        )

    async def _build_outcome(
        self,
        *,
        request: TurnRequest,
        context: AssembledContext,
        generation: Generation,
        capability: RuntimeCapability,
    ) -> _Outcome:
        """Validate one generation and turn it into the capability's typed result."""
        if capability is RuntimeCapability.MEMORY_EXTRACTION:
            return self._memory_outcome(context, generation)
        if capability is RuntimeCapability.ACTION_PLANNING:
            return await self._planning_outcome(context, generation)

        if generation.refused:
            return self._handoff_outcome(model_refusal())

        model = response_model_for(self.prompts, capability)
        draft = validate_generation(generation.text, model=model)
        if capability is RuntimeCapability.TONE:
            if not isinstance(draft, ToneDraft):
                raise ConfigurationError("The tone prompt resolved another response model.")
            return await self._reply_outcome(
                request,
                context,
                ConversationDraft(
                    body=draft.body,
                    intent="proposal",
                    confidence=draft.confidence,
                ),
            )
        if not isinstance(draft, ConversationDraft):
            raise ConfigurationError("The conversation prompt resolved another response model.")
        if draft.threadProposal is not None:
            return await self._thread_proposal_outcome(context, draft)
        return await self._reply_outcome(request, context, draft)

    async def _harness_outcome(
        self,
        request: TurnRequest,
        context: AssembledContext,
        *,
        capability: RuntimeCapability,
        pin: GenerationPin,
    ) -> tuple[_Outcome, Generation]:
        """Run the owner-shadow harness loop and type its final step.

        Each step is one ADK model turn over the same assembled context plus the
        tool results the loop fed back. The settled draft goes through the same
        proposal and reply paths a friend-thread turn uses, so the output gates,
        the memory outcome, and the policy decision stay in one place
        (C-003 revision 10, FEAT-004).
        """

        async def generate_step(step_context: AssembledContext) -> Generation:
            return await generate(
                step_context,
                capability=capability,
                pin=pin,
                settings=self.settings,
                prompts=self.prompts,
                model_gateway=self.model_gateway,
                telemetry=self.telemetry,
                agent_sessions=self.agent_sessions,
            )

        settled = await HarnessSession(
            toolbox=self.harness,
            settings=self.settings,
            events=self.harness_events,
        ).run(context, generate_step=generate_step)

        if settled.draft is None:
            return self._handoff_outcome(model_refusal()), settled.generation

        draft = settled.draft
        if draft.threadProposal is not None:
            outcome = await self._thread_proposal_outcome(context, draft)
            if outcome.thread_proposal is not None:
                self.harness_events.dispatch_proposed(
                    outcome.thread_proposal.shadowConsent
                )
            return outcome, settled.generation
        return await self._reply_outcome(request, context, draft), settled.generation

    async def _thread_proposal_outcome(
        self, context: AssembledContext, draft: ConversationDraft
    ) -> _Outcome:
        """Return the friend thread the owner's shadow proposes (FEAT-004).

        The runtime reads the friend candidate and the contact policy decision,
        then proposes; it creates no thread and sends no message. A blocked
        policy still returns the proposal because Screen 8 shows the rule on the
        card and the Conversation Service re-checks the decision at send
        (C-003 revision 9, C-001 revision 21).
        """
        handoff = conversation_handoff(
            confidence=draft.confidence,
            threshold=self.settings.confidence_threshold,
        )
        if handoff is not None:
            return self._handoff_outcome(handoff)
        outcome = await plan_thread_proposal(
            draft=draft,
            context=context,
            policy=self.policy,
            confidence_threshold=self.settings.confidence_threshold,
        )
        if outcome.handoff is not None:
            return self._handoff_outcome(outcome.handoff)
        if outcome.proposal is None:
            raise ConfigurationError("The conversation turn produced no proposal.")
        selected = draft.threadProposal
        if selected is None:
            raise ConfigurationError("The conversation turn carried no proposal draft.")
        proposal = outcome.proposal.model_copy(
            update={
                "draftBody": prepare_proposal_draft(
                    selected.draftBody,
                    context.thread,
                    templates=self.templates,
                    settings=self.settings,
                )
            }
        )
        return _Outcome(
            result_type="thread_proposal",
            confidence=outcome.confidence,
            thread_proposal=proposal,
            policy_decision_id=outcome.policy_decision_id,
        )

    async def _reply_outcome(
        self, request: TurnRequest, context: AssembledContext, draft: ConversationDraft
    ) -> _Outcome:
        """Apply the gates, then report what the turn did with the owner statement."""
        if draft.body is None:
            raise ConfigurationError("The conversation reply carried no body.")
        handoff = conversation_handoff(
            confidence=draft.confidence,
            threshold=self.settings.confidence_threshold,
        )
        if handoff is not None:
            return self._handoff_outcome(handoff)

        gated = await apply_output_gates(
            draft,
            context.thread,
            templates=self.templates,
            safety=self.safety,
            settings=self.settings,
        )
        # FEAT-002, C-003 revision 4: an owner statement is extracted in the same
        # turn, so the reply, its candidates, and the outcome commit together.
        memory = await extract_for_reply(
            request,
            context,
            settings=self.settings,
            prompts=self.prompts,
            model_gateway=self.model_gateway,
            telemetry=self.telemetry,
            agent_sessions=self.agent_sessions,
        )
        return _Outcome(
            result_type="reply",
            confidence=draft.confidence,
            reply=Reply(
                body=gated.body,
                intent=draft.intent,
                disclosureLabel=gated.disclosureLabel,
                memoryOutcome=memory.outcome,
            ),
            memory_candidates=memory.candidates if memory.outcome is not None else None,
        )

    def _memory_outcome(
        self, context: AssembledContext, generation: Generation
    ) -> _Outcome:
        """Return the candidate memories an extraction turn produced (FEAT-002)."""
        if generation.refused:
            extraction = extraction_failed()
        else:
            model = response_model_for(self.prompts, RuntimeCapability.MEMORY_EXTRACTION)
            draft = validate_generation(generation.text, model=model)
            if not isinstance(draft, MemoryExtractionDraft):
                raise ConfigurationError("The extraction prompt resolved another response model.")
            extraction = extract_candidates(
                draft=draft,
                thread_id=context.thread.thread.id,
                message_id=context.triggering_message_id,
                confidence_threshold=self.settings.confidence_threshold,
                existing_memories=context.memories,
            )

        confidence = max(
            (candidate.confidence for candidate in extraction.candidates), default=0.0
        )
        return _Outcome(
            result_type="memory_candidates",
            confidence=confidence,
            memory_candidates=extraction.candidates,
        )

    async def _planning_outcome(
        self, context: AssembledContext, generation: Generation
    ) -> _Outcome:
        """Return an action proposal constrained by the Policy Engine (FEAT-006)."""
        if generation.refused:
            return self._handoff_outcome(model_refusal())

        model = response_model_for(self.prompts, RuntimeCapability.ACTION_PLANNING)
        # A plan can be complete and still carry a mechanical shape deviation
        # (a word where confidence expects a number, a C-003 wrapper). Repair it
        # before the strict model rejects a recoverable plan (NFR-024).
        draft = validate_action_plan(generation.text, model=model)
        if not isinstance(draft, ActionPlanDraft):
            raise ConfigurationError("The planning prompt resolved another response model.")

        outcome = await plan_action(
            draft=draft,
            context=PlanningContext(
                thread_id=context.thread.thread.id,
                owner_user_id=context.thread.ownerUserId,
                shadow_id=context.thread.shadowId,
                friendship_id=context.thread.friendshipId,
                group_ids=list(context.thread.groupIds),
                policy_decision_id=context.policy_decision_id,
            ),
            policy=self.policy,
            tools=self.tools,
            confidence_threshold=self.settings.confidence_threshold,
        )
        if outcome.handoff is not None:
            return self._handoff_outcome(outcome.handoff)
        if outcome.proposal is None:
            raise ConfigurationError(
                "The planning turn produced neither a proposal nor a handoff."
            )
        return _Outcome(
            result_type="action_proposal",
            confidence=outcome.confidence,
            action_proposal=outcome.proposal,
            policy_decision_id=outcome.policy_decision_id,
        )

    @staticmethod
    def _handoff_outcome(decision: HandoffDecision) -> _Outcome:
        """Turn one handoff decision into the populated C-003 result."""
        return _Outcome(
            result_type="handoff",
            confidence=decision.confidence,
            handoff=decision.to_handoff(),
        )

    def _version_stamps(
        self,
        request: TurnRequest,
        context: AssembledContext,
        capability: RuntimeCapability,
        model_version: str,
        policy_decision_id: str | None,
    ) -> VersionStamps:
        return VersionStamps(
            runtimeVersion=__version__,
            adkVersion=installed_adk_version(),
            promptVersion=self.prompts.version_for(
                capability, prompt_variant(context, capability)
            ),
            templateVersion=self.templates.active_version("message_label"),
            toolSchemaVersion=self.tool_catalog.schemaVersion,
            modelVersion=model_version,
            policyDecisionId=policy_decision_id or request.context.policyDecisionId,
        )


def _dependency_failure(exc: UpstreamRejected, detail: str):
    """Map a typed upstream rejection to the C-003 failure class."""
    if exc.status == 429 or exc.code == "rate_limited":
        return RateLimited(detail, retry_after=exc.retry_after)
    return DependencyUnavailable(detail)
