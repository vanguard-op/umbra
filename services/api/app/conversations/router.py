"""HTTP surfaces for conversations (C-001, C-005; FEAT-004, FEAT-009).

``router`` is the owner and recipient surface mounted under ``/v1`` and owns the
``/threads`` paths. ``internal_router`` is the private C-005 thread-context read
the Shadow Runtime calls; it is mounted at the application root, never under
``/v1``. Every handler returns a typed schema declared by ``response_model`` and
lets the service own the transaction; the router never commits.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.conversations.dependencies import ConversationServiceDep
from app.conversations.problem import ConversationProblem, ThreadContextRoute
from app.conversations.schemas import (
    CreateMessageRequest,
    CreateThreadRequest,
    DomainProblem,
    MessagePage,
    SessionMessageSearchRequest,
    SessionMessageSearchResponse,
    ThreadContextRequest,
    ThreadContextResponse,
    ThreadDetail,
    ThreadMessage,
    ThreadModel,
    ThreadPage,
    ThreadProposalModel,
    ThreadProposalSendResult,
    UpdateThreadProposalRequest,
    UpdateThreadRequest,
)
from app.gateway.dependencies import (
    Principal,
    get_current_principal,
    get_idempotency_store,
    get_redis,
    rate_limit,
    require_idempotency_key,
)
from app.gateway.idempotency import IdempotencyStore, request_fingerprint
from app.identity.dependencies import require_active_account
from app.persistence.models.enums import ThreadKind, ThreadStatus

router = APIRouter()

# C-005: private service-network boundary. It is never included in ``router``, so
# the public owner surface cannot reach it.
internal_router = APIRouter(
    prefix="/internal/v1",
    tags=["Thread context"],
    route_class=ThreadContextRoute,
)

_read_limit = rate_limit(limit=120, window_seconds=60, scope="threads:read")
_write_limit = rate_limit(limit=60, window_seconds=60, scope="threads:write")

# C-005 declares 429 but sets no budget; the module supplies one per thread.
_CONTEXT_LIMIT = 120
_CONTEXT_WINDOW_SECONDS = 60
_CONTEXT_LIMIT_PREFIX = "ratelimit:thread-context:"

# The session search is a narrow read the harness may run several times a turn;
# its budget is per session and independent of the thread-context read.
_SEARCH_LIMIT = 60
_SEARCH_WINDOW_SECONDS = 60
_SEARCH_LIMIT_PREFIX = "ratelimit:session-search:"

PrincipalDep = Annotated[Principal, Depends(get_current_principal)]
IdempotencyDep = Annotated[IdempotencyStore, Depends(get_idempotency_store)]
IdempotencyKeyDep = Annotated[str, Depends(require_idempotency_key)]


@router.get(
    "/threads",
    response_model=ThreadPage,
    operation_id="listThreads",
    tags=["Threads"],
    dependencies=[Depends(_read_limit)],
)
async def list_threads(
    principal: PrincipalDep,
    service: ConversationServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    status_filter: Annotated[ThreadStatus | None, Query(alias="status")] = None,
    kind_filter: Annotated[ThreadKind | None, Query(alias="kind")] = None,
    q: Annotated[str | None, Query(max_length=200)] = None,
    waiting_for_owner: Annotated[bool | None, Query(alias="waitingForOwner")] = None,
) -> ThreadPage:
    """List the caller's threads, newest activity first."""
    return await service.list_threads(
        user_id=principal.userId,
        status=status_filter,
        kind=kind_filter,
        query=q,
        waiting_for_owner=waiting_for_owner,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "/threads",
    response_model=ThreadDetail,
    status_code=201,
    operation_id="createThread",
    tags=["Threads"],
    dependencies=[Depends(_write_limit), Depends(require_active_account)],
)
async def create_thread(
    payload: CreateThreadRequest,
    principal: PrincipalDep,
    service: ConversationServiceDep,
) -> ThreadDetail:
    """Open a thread; the Shadow Runtime owns the opening message."""
    return await service.create_thread(user_id=principal.userId, payload=payload)


@router.get(
    "/threads/{threadId}",
    response_model=ThreadDetail,
    operation_id="getThread",
    tags=["Threads"],
    dependencies=[Depends(_read_limit)],
)
async def get_thread(
    threadId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ConversationServiceDep,
) -> ThreadDetail:
    """Read one thread with its participants and the header projections."""
    return await service.get_thread(user_id=principal.userId, thread_id=threadId)


@router.patch(
    "/threads/{threadId}",
    response_model=ThreadModel,
    operation_id="updateThread",
    tags=["Threads"],
    dependencies=[Depends(_write_limit)],
)
async def update_thread(
    threadId: Annotated[str, Path(min_length=1)],
    payload: UpdateThreadRequest,
    principal: PrincipalDep,
    service: ConversationServiceDep,
) -> ThreadModel:
    """Pause, resume, close, or acknowledge the disclosure on a thread."""
    return await service.update_thread(
        user_id=principal.userId, thread_id=threadId, payload=payload
    )


@router.post(
    "/threads/{threadId}/takeover",
    response_model=ThreadDetail,
    operation_id="takeOverThread",
    tags=["Threads"],
    dependencies=[Depends(_write_limit)],
)
async def take_over_thread(
    threadId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ConversationServiceDep,
) -> ThreadDetail:
    """Record the owner's takeover and stop the shadow from replying."""
    return await service.take_over_thread(
        user_id=principal.userId, thread_id=threadId
    )


@router.get(
    "/threads/{threadId}/messages",
    response_model=MessagePage,
    operation_id="listMessages",
    tags=["Messages"],
    dependencies=[Depends(_read_limit)],
)
async def list_messages(
    threadId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ConversationServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    q: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
) -> MessagePage:
    """Read a thread's history, newest first, so the first page meets NFR-002.

    An optional q narrows the page to this thread's matching messages, so a
    harness search reads only the session the owner is in (C-001 revision 22).
    """
    return await service.list_messages(
        user_id=principal.userId,
        thread_id=threadId,
        cursor=cursor,
        limit=limit,
        query=q,
    )


@router.post(
    "/threads/{threadId}/messages",
    response_model=ThreadMessage,
    status_code=201,
    operation_id="createMessage",
    tags=["Messages"],
    dependencies=[Depends(_write_limit), Depends(require_active_account)],
)
async def create_message(
    threadId: Annotated[str, Path(min_length=1)],
    payload: CreateMessageRequest,
    principal: PrincipalDep,
    service: ConversationServiceDep,
    idempotency_key: IdempotencyKeyDep,
    idempotency: IdempotencyDep,
) -> ThreadMessage | JSONResponse:
    """Send a human message; an offline replay returns the first ThreadMessage."""
    fingerprint = request_fingerprint(
        {"threadId": threadId, "body": payload.body}
    )
    replay = await idempotency.begin(idempotency_key, fingerprint)
    if replay is not None:
        return JSONResponse(
            content=replay.body,
            status_code=replay.status_code,
            headers=replay.headers,
        )
    try:
        result = await service.create_message(
            user_id=principal.userId, thread_id=threadId, payload=payload
        )
    except Exception:
        await idempotency.abort(idempotency_key, fingerprint)
        raise
    await idempotency.complete(
        idempotency_key,
        fingerprint,
        status_code=201,
        body=result.model_dump(mode="json"),
    )
    return result


@router.patch(
    "/thread-proposals/{threadProposalId}",
    response_model=ThreadProposalModel,
    operation_id="updateThreadProposal",
    tags=["Thread proposals"],
    dependencies=[Depends(_write_limit), Depends(require_active_account)],
)
async def update_thread_proposal(
    threadProposalId: Annotated[str, Path(min_length=1)],
    payload: UpdateThreadProposalRequest,
    principal: PrincipalDep,
    service: ConversationServiceDep,
) -> ThreadProposalModel:
    """Edit the draft a waiting proposal would send."""
    return await service.update_thread_proposal(
        user_id=principal.userId, proposal_id=threadProposalId, payload=payload
    )


@router.post(
    "/thread-proposals/{threadProposalId}/send",
    response_model=ThreadProposalSendResult,
    operation_id="sendThreadProposal",
    tags=["Thread proposals"],
    dependencies=[Depends(_write_limit), Depends(require_active_account)],
)
async def send_thread_proposal(
    threadProposalId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ConversationServiceDep,
) -> ThreadProposalSendResult:
    """Open the proposed friend thread and send its draft as the first message."""
    return await service.send_thread_proposal(
        user_id=principal.userId, proposal_id=threadProposalId
    )


@router.post(
    "/thread-proposals/{threadProposalId}/cancel",
    response_model=ThreadProposalModel,
    operation_id="cancelThreadProposal",
    tags=["Thread proposals"],
    dependencies=[Depends(_write_limit), Depends(require_active_account)],
)
async def cancel_thread_proposal(
    threadProposalId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ConversationServiceDep,
) -> ThreadProposalModel:
    """Cancel a waiting proposal without opening a thread."""
    return await service.cancel_thread_proposal(
        user_id=principal.userId, proposal_id=threadProposalId
    )


async def _consume_thread_budget(
    redis: Redis, *, key: str, limit: int, window_seconds: int
) -> None:
    """Count one read against a per-thread budget and refuse it past the limit."""
    try:
        pipeline = redis.pipeline()
        pipeline.incr(key)
        pipeline.ttl(key)
        count, ttl = await pipeline.execute()
        if ttl < 0:
            await redis.expire(key, window_seconds)
            ttl = window_seconds
    except RedisError as exc:
        raise ConversationProblem.dependency_unavailable() from exc
    if count > limit:
        raise ConversationProblem.rate_limited(retry_after=int(ttl))


async def _context_rate_limit(
    payload: ThreadContextRequest,
    redis: Annotated[Redis, Depends(get_redis)],
) -> None:
    """Throttle thread-context reads per thread (NFR-019, C-005)."""
    await _consume_thread_budget(
        redis,
        key=f"{_CONTEXT_LIMIT_PREFIX}{payload.threadId}",
        limit=_CONTEXT_LIMIT,
        window_seconds=_CONTEXT_WINDOW_SECONDS,
    )


async def _session_search_rate_limit(
    payload: SessionMessageSearchRequest,
    redis: Annotated[Redis, Depends(get_redis)],
) -> None:
    """Throttle session-message searches per session (NFR-019, C-005)."""
    await _consume_thread_budget(
        redis,
        key=f"{_SEARCH_LIMIT_PREFIX}{payload.threadId}",
        limit=_SEARCH_LIMIT,
        window_seconds=_SEARCH_WINDOW_SECONDS,
    )


@internal_router.post(
    "/thread-context",
    response_model=ThreadContextResponse,
    operation_id="fetchThreadContext",
    dependencies=[Depends(_context_rate_limit)],
    responses={
        400: {
            "description": "The request does not match the declared shape.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
        404: {
            "description": "No thread with the requested identifier exists.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
        429: {
            "description": "The caller exceeded the thread-context rate limit.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
        503: {
            "description": "The conversation store could not answer.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
    },
)
async def fetch_thread_context(
    payload: ThreadContextRequest,
    service: ConversationServiceDep,
) -> ThreadContextResponse:
    """Return the thread, participants, messages, disclosure, and policy scope."""
    return await service.fetch_thread_context(payload)


@internal_router.post(
    "/session-messages/search",
    response_model=SessionMessageSearchResponse,
    operation_id="searchSessionMessages",
    dependencies=[Depends(_session_search_rate_limit)],
    responses={
        400: {
            "description": "The request does not match the declared shape.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
        404: {
            "description": "No session with the requested identifier exists.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
        429: {
            "description": "The caller exceeded the session-search rate limit.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
        503: {
            "description": "The conversation store could not answer.",
            "content": {
                "application/problem+json": {"schema": DomainProblem.model_json_schema()}
            },
        },
    },
)
async def search_session_messages(
    payload: SessionMessageSearchRequest,
    service: ConversationServiceDep,
) -> SessionMessageSearchResponse:
    """Return the named session's matching messages, newest first (C-005 rev 6)."""
    return await service.search_session_messages(payload)


__all__ = ["internal_router", "router"]
