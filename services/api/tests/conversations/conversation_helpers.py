"""Seed helpers and the fake Shadow Runtime client for the conversation tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select

from app.actions.models import Action, Approval
from app.actions.service import ActionProposalRecorder, ActionService
from app.conversations.runtime_client import TurnClient
from app.conversations.safety_jobs import SafetyCheckContext, SafetyJobsUnavailable
from app.conversations.schemas import (
    TurnActionProposal,
    TurnHandoff,
    TurnReply,
    TurnRequest,
    TurnResult,
    TurnThreadProposal,
    TurnVersionStamps,
)
from app.conversations.service import ConversationService
from app.persistence.database import Database
from app.persistence.models.conversations import (
    Message,
    Thread,
    ThreadParticipant,
    ThreadProposal,
)
from app.persistence.models.enums import (
    ActionClass,
    ActionStatus,
    ApprovalStatus,
    DisclosureState,
    FriendshipStatus,
    MessageStatus,
    ParticipantRole,
    RiskLevel,
    SenderType,
    ShadowConsent,
    ShadowStatus,
    ShadowTone,
    TargetService,
    ThreadKind,
    ThreadProposalStatus,
    ThreadStatus,
    UserLocale,
    UserRole,
    UserStatus,
)
from app.persistence.models.identity import Shadow, User
from app.persistence.models.social import Block, FriendGroup, FriendGroupMember, Friendship

NOW = datetime.now(UTC)
STAMPS = TurnVersionStamps(
    runtimeVersion="test-runtime",
    adkVersion="2.15.1",
    promptVersion="conversation-v1",
    templateVersion="first-message-v1",
    toolSchemaVersion="tools-v1",
    modelVersion="test-model",
)


def reply_result(
    *,
    body: str = "Shall we say Thursday at seven?",
    intent: str = "question",
    confidence: float = 0.9,
    label: str = "Dana's shadow, an AI agent",
    memory_outcome: str | None = None,
    memory_candidates: list[dict[str, object]] | None = None,
) -> TurnResult:
    return TurnResult(
        turnId=str(uuid4()),
        resultType="reply",
        reply=TurnReply(
            body=body,
            intent=intent,
            disclosureLabel=label,
            memoryOutcome=memory_outcome,
        ),
        memoryCandidates=memory_candidates,
        confidence=confidence,
        versionStamps=STAMPS,
    )


def handoff_result(*, reason: str = "low_confidence") -> TurnResult:
    return TurnResult(
        turnId=str(uuid4()),
        resultType="handoff",
        handoff=TurnHandoff(reason=reason, notifyOwner=True),
        confidence=0.2,
        versionStamps=STAMPS,
    )


def action_result(
    *,
    approval_required: bool = True,
    category: str = "scheduling",
    target_service: str = "calendar",
    description: str = "Book a table for two on Thursday at seven.",
    risk_level: str = "low",
    cost_cents: int = 0,
) -> TurnResult:
    return TurnResult(
        turnId=str(uuid4()),
        resultType="action_proposal",
        actionProposal=TurnActionProposal(
            category=category,
            targetService=target_service,
            description=description,
            riskLevel=risk_level,
            reversible=True,
            costCents=cost_cents,
            approvalRequired=approval_required,
        ),
        confidence=0.92,
        versionStamps=STAMPS,
    )


def thread_proposal_result(
    *,
    friendship_id: str,
    recipient_user_id: str,
    draft_body: str = "Hi Jonas, shall we get dinner this week?",
    shadow_consent: str = "persistent",
    confidence: float = 0.9,
) -> TurnResult:
    return TurnResult(
        turnId=str(uuid4()),
        resultType="thread_proposal",
        threadProposal=TurnThreadProposal(
            friendshipId=friendship_id,
            recipientUserId=recipient_user_id,
            draftBody=draft_body,
            shadowConsent=shadow_consent,
        ),
        confidence=confidence,
        versionStamps=STAMPS,
    )


class FakeTurnClient(TurnClient):
    """A programmable C-003 boundary that records every request it receives."""

    def __init__(self) -> None:
        self.requests: list[TurnRequest] = []
        self.result: TurnResult | None = None
        self.error: Exception | None = None

    async def run_turn(self, request: TurnRequest) -> TurnResult:
        self.requests.append(request)
        if self.error is not None:
            raise self.error
        if self.result is not None:
            return self.result
        return reply_result()


class StubCounterparts:
    """Deterministic account projections for tests that call the service directly."""

    async def get(self, user_id: str):
        return None

    async def get_many(self, user_ids: set[str]):
        return {}


class StubShadows:
    """Deterministic shadow projections for tests that call the service directly."""

    async def get(self, user_id: str):
        return None

    async def get_many(self, user_ids: set[str]):
        return {}


class StubFriends:
    """A friend-graph port with a fixed friendship and no groups or blocks."""

    def __init__(self, friendship=None) -> None:
        self.friendship = friendship

    async def get_for_participant(self, *, friendship_id: str, user_id: str):
        if self.friendship is None or self.friendship.id != friendship_id:
            return None
        return self.friendship

    async def find_friendship(self, first_user_id: str, second_user_id: str):
        return self.friendship

    async def list_accepted_friendships(self, *, user_id: str):
        # The stub holds at most one pair and no identity projection, so it
        # exposes no friend candidate; the route tests read the real modules.
        return []

    async def list_group_ids(self, *, owner_id: str, other_user_id: str) -> list[str]:
        return []

    async def blocks_between(self, first_user_id: str, second_user_id: str) -> bool:
        return False


class FakeSafetyJobQueue:
    """The safety publisher as an in-memory port the tests can inspect and fail."""

    def __init__(self) -> None:
        self.checks: list[SafetyCheckContext] = []
        self.releases: list[str] = []
        self.fail_checks = False
        self.fail_releases = False
        # When set, the check call at this zero-based index fails.
        self.fail_check_at: int | None = None
        self.fail_release_at: int | None = None

    async def enqueue_check(self, context: SafetyCheckContext, *, occurred_at) -> None:
        if self.fail_checks or self.fail_check_at == len(self.checks):
            raise SafetyJobsUnavailable("the safety queue is unavailable")
        self.checks.append(context)

    async def enqueue_release(self, *, hold_id: str, occurred_at) -> None:
        if self.fail_releases or self.fail_release_at == len(self.releases):
            raise SafetyJobsUnavailable("the safety queue is unavailable")
        self.releases.append(hold_id)


def build_service(
    database: Database,
    turn_client: TurnClient,
    *,
    friendship=None,
    safety: FakeSafetyJobQueue | None = None,
):
    """Build the conversation service around deterministic read ports."""
    return ConversationService(
        database=database,
        turns=turn_client,
        counterparts=StubCounterparts(),
        shadows=StubShadows(),
        friends=StubFriends(friendship),
        proposals=ActionProposalRecorder(ActionService(database=database)),
        safety=safety or FakeSafetyJobQueue(),
    )


async def create_user(
    database: Database,
    *,
    display_name: str = "Dana Whitfield",
    email: str | None = None,
    status: UserStatus = UserStatus.ACTIVE,
) -> User:
    user_id = str(uuid4())
    user = User(
        id=user_id,
        display_name=display_name,
        email=email or f"{user_id}@example.test",
        locale=UserLocale.EN_US,
        role=UserRole.USER,
        age_attested_at=NOW,
        status=status,
        created_at=NOW,
    )
    shadow = Shadow(
        user_id=user_id,
        name=f"{display_name.split()[0]}'s shadow",
        tone=ShadowTone.PLAIN,
        status=ShadowStatus.ACTIVE,
        model_version="test-model",
        created_at=NOW,
    )
    async with database.session() as session:
        session.add(user)
        session.add(shadow)
        await session.commit()
    return user


async def get_shadow(database: Database, user_id: str) -> Shadow:
    async with database.session() as session:
        shadow = await session.scalar(select(Shadow).where(Shadow.user_id == user_id))
    assert shadow is not None
    return shadow


async def create_friendship(
    database: Database,
    *,
    requester_id: str,
    addressee_id: str,
    status: FriendshipStatus = FriendshipStatus.ACCEPTED,
    shadow_consent: ShadowConsent = ShadowConsent.PERSISTENT,
) -> Friendship:
    friendship = Friendship(
        id=str(uuid4()),
        requester_id=requester_id,
        addressee_id=addressee_id,
        status=status,
        shadow_consent=shadow_consent,
        created_at=NOW,
        responded_at=NOW,
    )
    async with database.session() as session:
        session.add(friendship)
        await session.commit()
    return friendship


async def create_block(
    database: Database, *, user_id: str, blocked_user_id: str
) -> Block:
    block = Block(id=str(uuid4()), user_id=user_id, blocked_user_id=blocked_user_id, created_at=NOW)
    async with database.session() as session:
        session.add(block)
        await session.commit()
    return block


async def create_group(
    database: Database, *, owner_id: str, name: str, member_ids: list[str] | None = None
) -> FriendGroup:
    group = FriendGroup(id=str(uuid4()), owner_id=owner_id, name=name, created_at=NOW)
    async with database.session() as session:
        session.add(group)
        for member_id in member_ids or []:
            session.add(
                FriendGroupMember(
                    id=str(uuid4()),
                    group_id=group.id,
                    user_id=member_id,
                    added_at=NOW,
                )
            )
        await session.commit()
    return group


async def create_thread(
    database: Database,
    *,
    kind: ThreadKind,
    participant_ids: list[str],
    status: ThreadStatus = ThreadStatus.ACTIVE,
    pause_causes: list[str] | None = None,
    paused_by_user_id: str | None = None,
    paused_at: datetime | None = None,
    disclosure_state: DisclosureState = DisclosureState.LABELED,
    last_message_at: datetime | None = None,
) -> Thread:
    moment = last_message_at or NOW
    thread = Thread(
        id=str(uuid4()),
        kind=kind,
        status=status,
        pause_causes=pause_causes or [],
        paused_by_user_id=paused_by_user_id,
        paused_at=paused_at,
        disclosure_state=disclosure_state,
        created_at=moment - timedelta(minutes=1),
        last_message_at=moment,
    )
    async with database.session() as session:
        session.add(thread)
        for index, user_id in enumerate(participant_ids):
            session.add(
                ThreadParticipant(
                    id=str(uuid4()),
                    thread_id=thread.id,
                    user_id=user_id,
                    role=ParticipantRole.OWNER if index == 0 else ParticipantRole.RECIPIENT,
                    joined_at=NOW,
                )
            )
        await session.commit()
    return thread


async def create_thread_proposal(
    database: Database,
    *,
    owner_id: str,
    recipient_id: str,
    friendship_id: str,
    draft_body: str = "Hi Jonas, shall we get dinner this week?",
    status: ThreadProposalStatus = ThreadProposalStatus.PROPOSED,
    thread_id: str | None = None,
    created_at: datetime | None = None,
    decided_at: datetime | None = None,
) -> ThreadProposal:
    proposal = ThreadProposal(
        id=str(uuid4()),
        owner_user_id=owner_id,
        friendship_id=friendship_id,
        recipient_user_id=recipient_id,
        draft_body=draft_body,
        status=status,
        thread_id=thread_id,
        created_at=created_at or NOW,
        decided_at=decided_at,
    )
    async with database.session() as session:
        session.add(proposal)
        await session.commit()
    return proposal


async def create_pending_approval(
    database: Database,
    *,
    thread: Thread,
    owner: User,
    shadow: Shadow,
    category: ActionClass = ActionClass.SCHEDULING,
    description: str = "Book a table for two on Thursday at seven.",
    cost_cents: int = 0,
    parameters: dict[str, object] | None = None,
    expires_at: datetime | None = None,
    status: ApprovalStatus = ApprovalStatus.PENDING,
) -> tuple[Action, Approval]:
    """Seed the Approval and Action a waiting thread row projects (C-001 rev 13)."""
    action = Action(
        id=str(uuid4()),
        thread_id=thread.id,
        actor_shadow_id=shadow.id,
        owner_user_id=owner.id,
        category=category,
        target_service=(
            TargetService.STRIPE
            if category == ActionClass.PURCHASE
            else TargetService.CALENDAR
        ),
        description=description,
        parameters=parameters or {},
        risk_level=RiskLevel.LOW,
        status=ActionStatus.PROPOSED,
        reversible=True,
        cost_cents=cost_cents,
        created_at=NOW,
        idempotency_key=str(uuid4()),
    )
    approval = Approval(
        id=str(uuid4()),
        action_id=action.id,
        owner_user_id=owner.id,
        status=status,
        created_at=NOW,
        expires_at=expires_at or NOW + timedelta(hours=1),
    )
    async with database.session() as session:
        session.add(action)
        session.add(approval)
        await session.commit()
    return action, approval


async def add_message(
    database: Database,
    *,
    thread_id: str,
    sender_type: SenderType,
    body: str,
    disclosure_label: str = "",
    sender_user_id: str | None = None,
    sender_shadow_id: str | None = None,
    status: MessageStatus = MessageStatus.DELIVERED,
    created_at: datetime | None = None,
) -> Message:
    moment = created_at or NOW
    message = Message(
        id=str(uuid4()),
        thread_id=thread_id,
        sender_type=sender_type,
        sender_user_id=sender_user_id,
        sender_shadow_id=sender_shadow_id,
        body=body,
        disclosure_label=disclosure_label,
        status=status,
        created_at=moment,
    )
    async with database.session() as session:
        session.add(message)
        thread = await session.get(Thread, thread_id)
        assert thread is not None
        thread.last_message_at = moment
        await session.commit()
    return message
