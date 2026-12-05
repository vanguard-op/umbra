"""The fixed turn pipeline (C-003 revision 1).

intake -> session load -> context assembly -> pinned-model generation ->
Pydantic validation -> capability result -> output gates -> typed result ->
session and idempotency record. A repeated turn key returns the recorded result
before any client call. A failed gate ends the turn; it never falls through to
the next stage.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from shadow_runtime import __version__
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
from shadow_runtime.config import RuntimeCapability, Settings, installed_adk_version
from shadow_runtime.errors import (
    ConfigurationError,
    DependencyUnavailable,
    MalformedRequest,
    RateLimited,
)
from shadow_runtime.models.capabilities import (
    ActionPlanDraft,
    ConversationDraft,
    MemoryExtractionDraft,
    ToneDraft,
)
from shadow_runtime.models.domain import (
    PolicyDecisionRequest,
    PolicyDecisionScope,
    ProposedAction,
    ThreadContextRequest,
)
from shadow_runtime.models.turns import (
    ActionProposal,
    Handoff,
    MemoryCandidate,
    Reply,
    TurnRequest,
    TurnResult,
    VersionStamps,
)
from shadow_runtime.sessions.models import SessionStateError
from shadow_runtime.sessions.store import SessionStore
from shadow_runtime.telemetry.events import Telemetry
from shadow_runtime.turns.artifacts import PromptRegistry, TemplateStore, ToolCatalog
from shadow_runtime.turns.context import (
    AssembledContext,
    assemble_context,
    assemble_thread_view,
    resolve_capability,
)
from shadow_runtime.turns.gates import apply_output_gates
from shadow_runtime.turns.generation import Generation, generate
from shadow_runtime.turns.intake import check_intake
from shadow_runtime.turns.validation import response_model_for, validate_generation

logger = logging.getLogger("shadow_runtime.turns")


@dataclass
class _Outcome:
    """The populated field of one typed result before stamps are attached."""

    result_type: Literal["reply", "memory_candidates", "action_proposal", "handoff"]
    confidence: float
    reply: Reply | None = None
    memory_candidates: list[MemoryCandidate] | None = None
    action_proposal: ActionProposal | None = None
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

        capability = resolve_capability(request)

        try:
            thread_context = await self.conversation.fetch_thread_context(
                ThreadContextRequest(
                    threadId=request.threadId,
                    messageLimit=max(self.settings.context_message_limit, 1),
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
        )

        pin = self.settings.capability_pins.for_capability(capability)
        generation = await generate(
            context,
            capability=capability,
            pin=pin,
            settings=self.settings,
            prompts=self.prompts,
            model_gateway=self.model_gateway,
            telemetry=self.telemetry,
        )

        outcome = await self._build_outcome(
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

    async def _build_outcome(
        self,
        *,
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
            return _handoff("model_refusal", 0.0)

        model = response_model_for(self.prompts, capability)
        draft = validate_generation(generation.text, model=model)
        if capability is RuntimeCapability.TONE:
            if not isinstance(draft, ToneDraft):
                raise ConfigurationError("The tone prompt resolved another response model.")
            return await self._reply_outcome(
                context,
                ConversationDraft(
                    body=draft.body,
                    intent="proposal",
                    confidence=draft.confidence,
                ),
            )
        if not isinstance(draft, ConversationDraft):
            raise ConfigurationError("The conversation prompt resolved another response model.")
        return await self._reply_outcome(context, draft)

    async def _reply_outcome(
        self, context: AssembledContext, draft: ConversationDraft
    ) -> _Outcome:
        """Apply the confidence, disclosure, length, and safety gates."""
        if draft.confidence < self.settings.confidence_threshold:
            return _handoff("low_confidence", draft.confidence)

        gated = await apply_output_gates(
            draft,
            context.thread,
            templates=self.templates,
            safety=self.safety,
            settings=self.settings,
        )
        return _Outcome(
            result_type="reply",
            confidence=draft.confidence,
            reply=Reply(
                body=gated.body,
                intent=draft.intent,
                disclosureLabel=gated.disclosureLabel,
            ),
        )

    def _memory_outcome(
        self, context: AssembledContext, generation: Generation
    ) -> _Outcome:
        """Return the candidate memories an extraction turn produced (FEAT-002)."""
        if generation.refused:
            return _Outcome(result_type="memory_candidates", confidence=0.0, memory_candidates=[])

        model = response_model_for(self.prompts, RuntimeCapability.MEMORY_EXTRACTION)
        draft = validate_generation(generation.text, model=model)
        if not isinstance(draft, MemoryExtractionDraft):
            raise ConfigurationError("The extraction prompt resolved another response model.")

        candidates = [
            MemoryCandidate(
                kind=item.kind,
                content=item.content,
                confidence=item.confidence,
                sourceThreadId=context.thread.thread.id,
                sourceMessageId=item.sourceMessageId,
            )
            for item in draft.memories
            if item.confidence >= self.settings.confidence_threshold
        ][:20]
        confidence = max((item.confidence for item in draft.memories), default=0.0)
        return _Outcome(
            result_type="memory_candidates",
            confidence=confidence,
            memory_candidates=candidates,
        )

    async def _planning_outcome(
        self, context: AssembledContext, generation: Generation
    ) -> _Outcome:
        """Return an action proposal constrained by the Policy Engine (FEAT-006)."""
        if generation.refused:
            return _handoff("model_refusal", 0.0)

        model = response_model_for(self.prompts, RuntimeCapability.ACTION_PLANNING)
        draft = validate_generation(generation.text, model=model)
        if not isinstance(draft, ActionPlanDraft):
            raise ConfigurationError("The planning prompt resolved another response model.")
        if draft.confidence < self.settings.confidence_threshold:
            return _handoff("low_confidence", draft.confidence)

        proposal = ActionProposal(
            category=draft.category,
            targetService=draft.targetService,
            description=draft.description,
            riskLevel=draft.riskLevel,
            reversible=draft.reversible,
            costCents=draft.costCents,
            approvalRequired=True,
        )

        if context.thread.ownerUserId and context.thread.shadowId:
            decision, decision_id = await self._request_policy_decision(context, draft)
            if decision == "block":
                return _handoff("policy_blocked", draft.confidence)
            proposal = proposal.model_copy(update={"approvalRequired": decision == "ask"})
        else:
            # The context carries a decision but C-005 offers no lookup by id, so
            # the runtime cannot read its value; an unexplained decision fails
            # closed with an approval requirement rather than proposing an action.
            decision_id = context.policy_decision_id
            if decision_id is None:
                raise MalformedRequest(
                    "Action planning requires a policy decision for the proposed action."
                )

        return _Outcome(
            result_type="action_proposal",
            confidence=draft.confidence,
            action_proposal=proposal,
            policy_decision_id=decision_id,
        )

    async def _request_policy_decision(
        self, context: AssembledContext, draft: ActionPlanDraft
    ) -> tuple[str, str]:
        """Ask the Policy Engine for one decision; raise when it cannot answer."""
        owner_user_id = context.thread.ownerUserId
        actor_shadow_id = context.thread.shadowId
        if not (owner_user_id and actor_shadow_id):
            raise MalformedRequest(
                "Action planning requires the owner and shadow identifiers."
            )

        request = PolicyDecisionRequest(
            ownerUserId=owner_user_id,
            actorShadowId=actor_shadow_id,
            threadId=context.thread.thread.id,
            scope=_policy_scope(context.thread.friendshipId, context.thread.groupIds),
            proposedAction=ProposedAction(
                category=draft.category,
                targetService=draft.targetService,
                description=draft.description,
                riskLevel=draft.riskLevel,
                costCents=draft.costCents,
            ),
        )
        try:
            decision = await self.policy.request_decision(request)
        except UpstreamRejected as exc:
            raise _dependency_failure(
                exc, "The Policy Engine rejected the turn."
            ) from exc
        except (ServiceUnavailable, MalformedUpstream) as exc:
            raise DependencyUnavailable("The Policy Engine is unavailable.") from exc

        if decision.decision == "block":
            return "block", decision.decisionId
        return decision.decision, decision.decisionId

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
            promptVersion=self.prompts.entry(capability).activeVersion,
            templateVersion=self.templates.active_version("message_label"),
            toolSchemaVersion=self.tool_catalog.schemaVersion,
            modelVersion=model_version,
            policyDecisionId=policy_decision_id or request.context.policyDecisionId,
        )


def _policy_scope(
    friendship_id: str | None, group_ids: list[str]
) -> PolicyDecisionScope | None:
    """Carry the scope the thread context supplied; never infer one (C-005 rev 2)."""
    if friendship_id is None and not group_ids:
        return None
    return PolicyDecisionScope(friendshipId=friendship_id, groupIds=list(group_ids))


def _handoff(
    reason: Literal["low_confidence", "model_refusal", "policy_blocked", "owner_requested"],
    confidence: float,
) -> _Outcome:
    return _Outcome(
        result_type="handoff",
        confidence=confidence,
        handoff=Handoff(reason=reason, notifyOwner=True),
    )


def _dependency_failure(exc: UpstreamRejected, detail: str):
    """Map a typed upstream rejection to the C-003 failure class."""
    if exc.status == 429 or exc.code == "rate_limited":
        return RateLimited(detail, retry_after=exc.retry_after)
    return DependencyUnavailable(detail)
