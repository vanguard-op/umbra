"""HTTP surface for the friend graph (C-001; FEAT-003, FEAT-010).

The router validates the wire shape and delegates every rule to the service. The
gateway mounts this router under ``/v1``; the module holds no transaction logic.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from fastapi.responses import JSONResponse

from app.friends.counterparts import IdentityCounterparts
from app.friends.invite_delivery import NotificationInviteDelivery
from app.friends.schemas import (
    AddFriendGroupMemberRequest,
    BlockModel,
    BlockPage,
    CreateBlockRequest,
    CreateFriendGroupRequest,
    CreateFriendshipRequest,
    CreateInviteRequest,
    DecideFriendshipRequest,
    DeclineInviteResponse,
    FriendGroupMemberModel,
    FriendGroupMemberPage,
    FriendGroupModel,
    FriendGroupPage,
    FriendshipModel,
    FriendshipPage,
    FriendshipVoiceModel,
    InviteContext,
    InviteLink,
    InvitePage,
    PutFriendshipVoiceRequest,
    ResolveInviteRequest,
    UpdateFriendGroupRequest,
    UpdateFriendshipRequest,
)
from app.friends.service import FriendGraphService
from app.gateway.dependencies import (
    Principal,
    get_current_principal,
    get_database,
    get_idempotency_store,
    require_idempotency_key,
)
from app.gateway.idempotency import IdempotencyStore, request_fingerprint
from app.identity.dependencies import IdentityServiceDep, require_active_account
from app.notifications.dependencies import NotificationServiceDep
from app.persistence.database import Database
from app.persistence.models.enums import FriendshipStatus, InviteStatus

router = APIRouter()

PrincipalDep = Annotated[Principal, Depends(get_current_principal)]
DatabaseDep = Annotated[Database, Depends(get_database)]
IdempotencyDep = Annotated[IdempotencyStore, Depends(get_idempotency_store)]
IdempotencyKeyDep = Annotated[str, Depends(require_idempotency_key)]


def get_friend_graph_service(
    database: DatabaseDep,
    identity: IdentityServiceDep,
    notifications: NotificationServiceDep,
) -> FriendGraphService:
    """Build the module service around the process database, identity, and notifications."""
    return FriendGraphService(
        database,
        IdentityCounterparts(identity),
        NotificationInviteDelivery(notifications),
    )


ServiceDep = Annotated[FriendGraphService, Depends(get_friend_graph_service)]


@router.get(
    "/friendships",
    response_model=FriendshipPage,
    operation_id="listFriendships",
    tags=["Friendships"],
)
async def list_friendships(
    principal: PrincipalDep,
    service: ServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    status_filter: Annotated[FriendshipStatus | None, Query(alias="status")] = None,
) -> FriendshipPage:
    """List the caller's friendships, separated by status."""
    return await service.list_friendships(
        user_id=principal.userId,
        status=status_filter,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "/friendships",
    response_model=FriendshipModel,
    status_code=201,
    operation_id="createFriendship",
    tags=["Friendships"],
    dependencies=[Depends(require_active_account)],
)
async def create_friendship(
    payload: CreateFriendshipRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> FriendshipModel:
    """Send a friend request; a mutual request merges into the pending entry."""
    return await service.create_friendship(requester_id=principal.userId, payload=payload)


@router.patch(
    "/friendships/{friendshipId}",
    response_model=FriendshipModel,
    operation_id="updateFriendship",
    tags=["Friendships"],
    dependencies=[Depends(require_active_account)],
)
async def update_friendship(
    friendshipId: Annotated[str, Path(min_length=1)],
    payload: UpdateFriendshipRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> FriendshipModel:
    """Change the consent scope either party sees."""
    return await service.update_friendship(
        user_id=principal.userId,
        friendship_id=friendshipId,
        payload=payload,
    )


@router.delete(
    "/friendships/{friendshipId}",
    status_code=204,
    response_class=Response,
    operation_id="revokeFriendship",
    tags=["Friendships"],
)
async def revoke_friendship(
    friendshipId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ServiceDep,
) -> Response:
    """Revoke a friendship; new shadow threads are blocked from that point."""
    await service.revoke_friendship(
        user_id=principal.userId, friendship_id=friendshipId
    )
    return Response(status_code=204)


@router.post(
    "/friendships/{friendshipId}/decision",
    response_model=FriendshipModel,
    operation_id="decideFriendship",
    tags=["Friendships"],
    dependencies=[Depends(require_active_account)],
)
async def decide_friendship(
    friendshipId: Annotated[str, Path(min_length=1)],
    payload: DecideFriendshipRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> FriendshipModel:
    """Accept or decline the request as its addressee."""
    return await service.decide_friendship(
        user_id=principal.userId,
        friendship_id=friendshipId,
        payload=payload,
    )


@router.get(
    "/friendships/{friendshipId}/voice",
    response_model=FriendshipVoiceModel,
    operation_id="getFriendshipVoice",
    tags=["Friendships"],
)
async def get_friendship_voice(
    friendshipId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ServiceDep,
) -> FriendshipVoiceModel:
    """Return the caller's voice override for one friend, or 404 when none is set."""
    return await service.get_friendship_voice(
        user_id=principal.userId, friendship_id=friendshipId
    )


@router.put(
    "/friendships/{friendshipId}/voice",
    response_model=FriendshipVoiceModel,
    operation_id="putFriendshipVoice",
    tags=["Friendships"],
    dependencies=[Depends(require_active_account)],
)
async def put_friendship_voice(
    friendshipId: Annotated[str, Path(min_length=1)],
    payload: PutFriendshipVoiceRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> FriendshipVoiceModel:
    """Create or replace the voice the caller's shadow uses for this friend."""
    return await service.put_friendship_voice(
        user_id=principal.userId,
        friendship_id=friendshipId,
        payload=payload,
    )


@router.delete(
    "/friendships/{friendshipId}/voice",
    status_code=204,
    operation_id="deleteFriendshipVoice",
    tags=["Friendships"],
    dependencies=[Depends(require_active_account)],
)
async def delete_friendship_voice(
    friendshipId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ServiceDep,
) -> Response:
    """Remove the override and return the friend to the shadow voice."""
    await service.delete_friendship_voice(
        user_id=principal.userId, friendship_id=friendshipId
    )
    return Response(status_code=204)


@router.get(
    "/invites",
    response_model=InvitePage,
    operation_id="listInvites",
    tags=["Invites"],
)
async def list_invites(
    principal: PrincipalDep,
    service: ServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    status_filter: Annotated[InviteStatus | None, Query(alias="status")] = None,
) -> InvitePage:
    """List the owner's invitations, newest first."""
    return await service.list_invites(
        owner_id=principal.userId,
        status=status_filter,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "/invites",
    response_model=InviteLink,
    status_code=201,
    operation_id="createInvite",
    tags=["Invites"],
    dependencies=[Depends(require_active_account)],
)
async def create_invite(
    principal: PrincipalDep,
    service: ServiceDep,
    payload: CreateInviteRequest | None = None,
) -> InviteLink:
    """Create a single-use, seven-day invitation and return its link token once."""
    return await service.create_invite(
        owner_id=principal.userId,
        payload=payload or CreateInviteRequest(),
    )


@router.get(
    "/invites/{inviteToken}",
    response_model=InviteContext,
    operation_id="getInviteContext",
    tags=["Invites"],
)
async def get_invite_context(
    inviteToken: Annotated[str, Path(min_length=1)],
    service: ServiceDep,
) -> InviteContext:
    """Public read used to resume a signed-out recipient at the consent step."""
    return await service.get_invite_context(token=inviteToken)


@router.post(
    "/invites/{inviteToken}/resolution",
    response_model=FriendshipModel,
    operation_id="resolveInvite",
    tags=["Invites"],
    dependencies=[Depends(require_active_account)],
)
async def resolve_invite(
    inviteToken: Annotated[str, Path(min_length=1)],
    payload: ResolveInviteRequest,
    principal: PrincipalDep,
    service: ServiceDep,
    idempotency_key: IdempotencyKeyDep,
    idempotency: IdempotencyDep,
) -> FriendshipModel | JSONResponse:
    """Resolve a single-use invitation into a pending friendship."""
    fingerprint = request_fingerprint(
        {"inviteToken": inviteToken, **payload.model_dump(mode="json")}
    )
    replay = await idempotency.begin(idempotency_key, fingerprint)
    if replay is not None:
        return JSONResponse(
            content=replay.body,
            status_code=replay.status_code,
            headers=replay.headers,
        )
    try:
        result = await service.resolve_invite(
            recipient_id=principal.userId,
            token=inviteToken,
            payload=payload,
        )
    except Exception:
        await idempotency.abort(idempotency_key, fingerprint)
        raise
    await idempotency.complete(
        idempotency_key,
        fingerprint,
        status_code=200,
        body=result.model_dump(mode="json"),
    )
    return result


@router.post(
    "/invites/{inviteToken}/decline",
    response_model=DeclineInviteResponse,
    operation_id="declineInvite",
    tags=["Invites"],
    dependencies=[Depends(require_active_account)],
)
async def decline_invite(
    inviteToken: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ServiceDep,
    idempotency_key: IdempotencyKeyDep,
    idempotency: IdempotencyDep,
) -> DeclineInviteResponse | JSONResponse:
    """Decline an invitation, consuming it and closing the friendship in one transaction."""
    fingerprint = request_fingerprint({"inviteToken": inviteToken})
    replay = await idempotency.begin(idempotency_key, fingerprint)
    if replay is not None:
        return JSONResponse(
            content=replay.body,
            status_code=replay.status_code,
            headers=replay.headers,
        )
    try:
        result = await service.decline_invite(
            recipient_id=principal.userId,
            token=inviteToken,
        )
    except Exception:
        await idempotency.abort(idempotency_key, fingerprint)
        raise
    await idempotency.complete(
        idempotency_key,
        fingerprint,
        status_code=200,
        body=result.model_dump(mode="json"),
    )
    return result


@router.get(
    "/friend-groups",
    response_model=FriendGroupPage,
    operation_id="listFriendGroups",
    tags=["Friend Groups"],
)
async def list_friend_groups(
    principal: PrincipalDep,
    service: ServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> FriendGroupPage:
    """List the named groups the owner can use as policy scopes."""
    return await service.list_groups(
        owner_id=principal.userId, cursor=cursor, limit=limit
    )


@router.post(
    "/friend-groups",
    response_model=FriendGroupModel,
    status_code=201,
    operation_id="createFriendGroup",
    tags=["Friend Groups"],
)
async def create_friend_group(
    payload: CreateFriendGroupRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> FriendGroupModel:
    """Create a named friend group."""
    return await service.create_group(owner_id=principal.userId, payload=payload)


@router.patch(
    "/friend-groups/{groupId}",
    response_model=FriendGroupModel,
    operation_id="updateFriendGroup",
    tags=["Friend Groups"],
)
async def update_friend_group(
    groupId: Annotated[str, Path(min_length=1)],
    payload: UpdateFriendGroupRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> FriendGroupModel:
    """Rename a friend group."""
    return await service.update_group(
        owner_id=principal.userId, group_id=groupId, payload=payload
    )


@router.delete(
    "/friend-groups/{groupId}",
    status_code=204,
    response_class=Response,
    operation_id="deleteFriendGroup",
    tags=["Friend Groups"],
)
async def delete_friend_group(
    groupId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ServiceDep,
) -> Response:
    """Delete a group with its memberships and every group-scoped rule."""
    await service.delete_group(owner_id=principal.userId, group_id=groupId)
    return Response(status_code=204)


@router.get(
    "/friend-groups/{groupId}/members",
    response_model=FriendGroupMemberPage,
    operation_id="listFriendGroupMembers",
    tags=["Friend Groups"],
)
async def list_friend_group_members(
    groupId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> FriendGroupMemberPage:
    """List one group's memberships."""
    return await service.list_group_members(
        owner_id=principal.userId,
        group_id=groupId,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "/friend-groups/{groupId}/members",
    response_model=FriendGroupMemberModel,
    status_code=201,
    operation_id="addFriendGroupMember",
    tags=["Friend Groups"],
)
async def add_friend_group_member(
    groupId: Annotated[str, Path(min_length=1)],
    payload: AddFriendGroupMemberRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> FriendGroupMemberModel:
    """Add one user to a friend group."""
    return await service.add_group_member(
        owner_id=principal.userId, group_id=groupId, payload=payload
    )


@router.delete(
    "/friend-groups/{groupId}/members/{userId}",
    status_code=204,
    response_class=Response,
    operation_id="removeFriendGroupMember",
    tags=["Friend Groups"],
)
async def remove_friend_group_member(
    groupId: Annotated[str, Path(min_length=1)],
    userId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ServiceDep,
) -> Response:
    """Remove one membership from a group."""
    await service.remove_group_member(
        owner_id=principal.userId, group_id=groupId, user_id=userId
    )
    return Response(status_code=204)


@router.get(
    "/blocks",
    response_model=BlockPage,
    operation_id="listBlocks",
    tags=["Blocks"],
)
async def list_blocks(
    principal: PrincipalDep,
    service: ServiceDep,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> BlockPage:
    """List the people the owner has blocked."""
    return await service.list_blocks(
        user_id=principal.userId, cursor=cursor, limit=limit
    )


@router.post(
    "/blocks",
    response_model=BlockModel,
    status_code=201,
    operation_id="createBlock",
    tags=["Blocks"],
)
async def create_block(
    payload: CreateBlockRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> BlockModel:
    """Block one person; their requests are discarded from then on."""
    return await service.create_block(user_id=principal.userId, payload=payload)


@router.delete(
    "/blocks/{blockId}",
    status_code=204,
    response_class=Response,
    operation_id="deleteBlock",
    tags=["Blocks"],
)
async def delete_block(
    blockId: Annotated[str, Path(min_length=1)],
    principal: PrincipalDep,
    service: ServiceDep,
) -> Response:
    """Remove a block; consent remains none until it is granted again."""
    await service.delete_block(user_id=principal.userId, block_id=blockId)
    return Response(status_code=204)


__all__ = ["router"]
