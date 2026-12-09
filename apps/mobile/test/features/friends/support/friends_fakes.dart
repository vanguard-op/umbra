import 'dart:async';

import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/friends/data/friends_api.dart';
import 'package:umbra/features/friends/data/friends_cache.dart';
import 'package:umbra/features/friends/data/friends_format.dart';
import 'package:umbra/features/friends/data/friends_models.dart';

final friendsTestNow = DateTime.utc(2026, 12, 5, 12);
final friendsTestCreatedAt = DateTime.utc(2026, 12, 5, 10);
final friendsTestExpiry = DateTime.utc(2026, 12, 12, 10);

FriendshipListItem friendshipItem(
  String id, {
  String requesterId = 'user-2',
  String addresseeId = 'user-1',
  String status = 'pending',
  String consent = 'one_time',
  String name = 'Ravi Menon',
  String counterpartId = 'user-2',
  DateTime? createdAt,
}) {
  return FriendshipListItem(
    friendship: FriendshipEntity(
      id: id,
      requesterId: requesterId,
      addresseeId: addresseeId,
      status: status,
      shadowConsent: consent,
      createdAt: createdAt ?? friendsTestCreatedAt,
    ),
    counterpart: FriendUserSummary(id: counterpartId, displayName: name),
  );
}

BlockEntity friendBlock({
  String id = 'block-1',
  String userId = 'user-1',
  String blockedUserId = 'user-2',
}) {
  return BlockEntity(
    id: id,
    userId: userId,
    blockedUserId: blockedUserId,
    createdAt: friendsTestCreatedAt,
  );
}

FriendGroupEntity friendGroup(String id, {String name = 'Close friends'}) {
  return FriendGroupEntity(
    id: id,
    ownerId: 'user-1',
    name: name,
    createdAt: friendsTestCreatedAt,
  );
}

FriendGroupMemberEntity friendGroupMember(
  String groupId,
  String userId, {
  String? id,
}) {
  return FriendGroupMemberEntity(
    id: id ?? '$groupId-$userId',
    groupId: groupId,
    userId: userId,
    addedAt: friendsTestCreatedAt,
  );
}

InviteEntity inviteEntity(
  String id, {
  String status = 'pending',
  String? email,
  DateTime? expiresAt,
}) {
  return InviteEntity(
    id: id,
    ownerId: 'user-1',
    invitedEmail: email,
    status: status,
    createdAt: friendsTestCreatedAt,
    expiresAt: expiresAt ?? friendsTestExpiry,
  );
}

class FriendDecision {
  const FriendDecision({
    required this.friendshipId,
    required this.status,
    this.shadowConsent,
  });

  final String friendshipId;
  final String status;
  final String? shadowConsent;
}

/// A C-001 friend API with scripted pages, no network, and captured writes.
class FakeFriendsApi implements FriendsApi {
  FakeFriendsApi({
    this.accepted = const [],
    this.blocked = const [],
    this.pending = const [],
    List<BlockEntity>? blocks,
    this.groups = const [],
    Map<String, List<FriendGroupMemberEntity>>? groupMembers,
    this.invites = const [],
    this.acceptedError = false,
    this.blockedError = false,
    this.blocksError = false,
    this.blockError = false,
    this.unblockError = false,
    this.consentError = false,
    this.removeError = false,
    this.pendingError = false,
    this.groupsError = false,
    this.groupMembersError = false,
    this.groupWriteError = false,
    this.groupDeleteConflict = false,
    this.memberWriteError = false,
    this.invitesError = false,
    this.createError,
    this.decideError,
    this.createdInvite,
    this.hold,
  }) : blocks = blocks ?? const [],
       groupMembers = groupMembers ?? {};

  List<FriendshipListItem> accepted;
  List<FriendshipListItem> blocked;
  List<FriendshipListItem> pending;
  List<BlockEntity> blocks;
  List<FriendGroupEntity> groups;
  Map<String, List<FriendGroupMemberEntity>> groupMembers;
  List<InviteEntity> invites;
  bool acceptedError;
  bool blockedError;
  bool blocksError;
  bool blockError;
  bool unblockError;
  bool consentError;
  bool removeError;
  bool pendingError;
  bool groupsError;
  bool groupMembersError;
  bool groupWriteError;
  bool groupDeleteConflict;
  bool memberWriteError;
  bool invitesError;
  FriendActionFailure? createError;
  FriendActionFailure? decideError;
  InviteEntity? createdInvite;
  Future<void>? hold;

  int acceptedCalls = 0;
  int blockedCalls = 0;
  int allCalls = 0;
  int blockReadCalls = 0;
  int blockCalls = 0;
  int unblockCalls = 0;
  int consentCalls = 0;
  int removeCalls = 0;
  String? lastConsentScope;
  String? lastRemovedFriendshipId;
  int pendingCalls = 0;
  int groupCalls = 0;
  int groupMemberCalls = 0;
  int createGroupCalls = 0;
  int renameGroupCalls = 0;
  int deleteGroupCalls = 0;
  int addMemberCalls = 0;
  int removeMemberCalls = 0;
  final List<String> createdGroupNames = [];
  final List<String> renamedGroupNames = [];
  String? lastDeletedGroupId;
  String? lastAddedMemberId;
  String? lastRemovedMemberId;
  int inviteCalls = 0;
  int createCalls = 0;
  final List<String?> invitedEmails = [];
  final List<FriendDecision> decisions = [];
  String? lastCreatedToken;

  @override
  Future<FriendshipPage> listFriendships({
    String? status,
    String? cursor,
    int limit = 100,
  }) async {
    if (hold != null) {
      await hold;
    }
    if (status == 'accepted') {
      acceptedCalls++;
      if (acceptedError) {
        throw const ApiException(NetworkFailure());
      }
      return FriendshipPage(items: accepted, nextCursor: null);
    }
    if (status == 'blocked') {
      blockedCalls++;
      if (blockedError) {
        throw const ApiException(NetworkFailure());
      }
      return FriendshipPage(items: blocked, nextCursor: null);
    }
    if (status == null || status.isEmpty) {
      allCalls++;
      if (acceptedError || blockedError || pendingError) {
        throw const ApiException(NetworkFailure());
      }
      return FriendshipPage(
        items: [...accepted, ...blocked, ...pending],
        nextCursor: null,
      );
    }
    pendingCalls++;
    if (pendingError) {
      throw const ApiException(NetworkFailure());
    }
    return FriendshipPage(items: pending, nextCursor: null);
  }

  @override
  Future<FriendGroupPage> listFriendGroups({
    String? cursor,
    int limit = 100,
  }) async {
    if (hold != null) {
      await hold;
    }
    groupCalls++;
    if (groupsError) {
      throw const ApiException(NetworkFailure());
    }
    return FriendGroupPage(items: groups, nextCursor: null);
  }

  @override
  Future<FriendGroupEntity> createFriendGroup(String name) async {
    createGroupCalls++;
    createdGroupNames.add(name);
    if (groupWriteError) {
      throw const ApiException(ServerFailure());
    }
    if (groups.any(
      (group) => group.name.toLowerCase() == name.trim().toLowerCase(),
    )) {
      throw const ApiException(ConflictFailure());
    }
    final group = friendGroup('group-${groups.length + 1}', name: name.trim());
    groups = [...groups, group];
    groupMembers[group.id] = const [];
    return group;
  }

  @override
  Future<FriendGroupEntity> renameFriendGroup(
    String groupId,
    String name,
  ) async {
    renameGroupCalls++;
    renamedGroupNames.add(name);
    if (groupWriteError) {
      throw const ApiException(ServerFailure());
    }
    final existing = groups.where((group) => group.id == groupId);
    if (existing.isEmpty) {
      throw const ApiException(NotFoundFailure());
    }
    final renamed = existing.first.copyWith(name: name.trim());
    groups = [
      for (final group in groups)
        if (group.id == groupId) renamed else group,
    ];
    return renamed;
  }

  @override
  Future<void> deleteFriendGroup(String groupId) async {
    deleteGroupCalls++;
    lastDeletedGroupId = groupId;
    if (groupDeleteConflict) {
      throw const ApiException(ConflictFailure());
    }
    if (groupWriteError) {
      throw const ApiException(ServerFailure());
    }
    groups = [
      for (final group in groups)
        if (group.id != groupId) group,
    ];
    groupMembers.remove(groupId);
  }

  @override
  Future<FriendGroupMemberPage> listFriendGroupMembers(
    String groupId, {
    String? cursor,
    int limit = 100,
  }) async {
    groupMemberCalls++;
    if (groupMembersError) {
      throw const ApiException(NetworkFailure());
    }
    return FriendGroupMemberPage(
      items: groupMembers[groupId] ?? const [],
      nextCursor: null,
    );
  }

  @override
  Future<FriendGroupMemberPage> listAllFriendGroupMembers(
    String groupId, {
    int pageSize = 100,
  }) => listFriendGroupMembers(groupId, limit: pageSize);

  @override
  Future<FriendGroupMemberEntity> addFriendGroupMember(
    String groupId,
    String userId,
  ) async {
    addMemberCalls++;
    lastAddedMemberId = userId;
    if (memberWriteError) {
      throw const ApiException(ServerFailure());
    }
    final member = friendGroupMember(groupId, userId);
    groupMembers[groupId] = [...?groupMembers[groupId], member];
    return member;
  }

  @override
  Future<void> removeFriendGroupMember(String groupId, String userId) async {
    removeMemberCalls++;
    lastRemovedMemberId = userId;
    if (memberWriteError) {
      throw const ApiException(ServerFailure());
    }
    groupMembers[groupId] = [
      for (final member in groupMembers[groupId] ?? const [])
        if (member.userId != userId) member,
    ];
  }

  @override
  Future<FriendshipEntity> updateConsent(
    String friendshipId, {
    required String shadowConsent,
  }) async {
    consentCalls++;
    lastConsentScope = shadowConsent;
    if (consentError) {
      throw const ApiException(ServerFailure());
    }
    final item = accepted.firstWhere(
      (entry) => entry.friendship.id == friendshipId,
      orElse: () => friendshipItem(friendshipId, status: 'accepted'),
    );
    final updated = item.friendship.copyWith(shadowConsent: shadowConsent);
    accepted = [
      for (final entry in accepted)
        if (entry.friendship.id == friendshipId)
          entry.copyWith(friendship: updated)
        else
          entry,
    ];
    return updated;
  }

  @override
  Future<void> revokeFriendship(String friendshipId) async {
    removeCalls++;
    lastRemovedFriendshipId = friendshipId;
    if (removeError) {
      throw const ApiException(ServerFailure());
    }
    accepted = [
      for (final entry in accepted)
        if (entry.friendship.id != friendshipId) entry,
    ];
    blocked = [
      for (final entry in blocked)
        if (entry.friendship.id != friendshipId) entry,
    ];
  }

  @override
  Future<BlockPage> listBlocks({String? cursor, int limit = 100}) async {
    blockReadCalls++;
    if (blocksError) {
      throw const ApiException(NetworkFailure());
    }
    return BlockPage(items: blocks, nextCursor: null);
  }

  @override
  Future<BlockEntity> createBlock(String blockedUserId) async {
    blockCalls++;
    if (blockError) {
      throw const ApiException(ServerFailure());
    }
    final block = friendBlock(
      id: 'block-${blocks.length + 1}',
      blockedUserId: blockedUserId,
    );
    blocks = [...blocks, block];
    return block;
  }

  @override
  Future<void> deleteBlock(String blockId) async {
    unblockCalls++;
    if (unblockError) {
      throw const ApiException(ServerFailure());
    }
    blocks = [
      for (final block in blocks)
        if (block.id != blockId) block,
    ];
  }

  @override
  Future<InvitePage> listInvites({
    String? status,
    String? cursor,
    int limit = 100,
  }) async {
    if (hold != null) {
      await hold;
    }
    inviteCalls++;
    if (invitesError) {
      throw const ApiException(NetworkFailure());
    }
    return InvitePage(items: invites, nextCursor: null);
  }

  @override
  Future<InviteLinkEntity> createInvite({String? invitedEmail}) async {
    createCalls++;
    invitedEmails.add(invitedEmail);
    final failure = createError;
    if (failure == FriendActionFailure.offline) {
      throw const ApiException(NetworkFailure());
    }
    if (failure == FriendActionFailure.session) {
      throw const ApiException(UnauthorizedFailure());
    }
    if (failure == FriendActionFailure.forbidden) {
      throw const ApiException(ForbiddenFailure());
    }
    if (failure == FriendActionFailure.conflict) {
      throw const ApiException(ConflictFailure());
    }
    if (failure == FriendActionFailure.invalid) {
      throw const ApiException(ValidationFailure());
    }
    if (failure == FriendActionFailure.unavailable) {
      throw const ApiException(ServerFailure());
    }
    if (failure == FriendActionFailure.error) {
      throw const ApiException(MalformedResponseFailure());
    }
    final invite =
        createdInvite ??
        inviteEntity('invite-${createCalls + 1}', email: invitedEmail);
    lastCreatedToken = 'token-$createCalls';
    return InviteLinkEntity(invite: invite, token: lastCreatedToken!);
  }

  @override
  Future<FriendshipEntity> decideFriendship(
    String friendshipId, {
    required String status,
    String? shadowConsent,
  }) async {
    decisions.add(
      FriendDecision(
        friendshipId: friendshipId,
        status: status,
        shadowConsent: shadowConsent,
      ),
    );
    final failure = decideError;
    if (failure != null) {
      throw switch (failure) {
        FriendActionFailure.offline => const ApiException(NetworkFailure()),
        FriendActionFailure.session => const ApiException(
          UnauthorizedFailure(),
        ),
        FriendActionFailure.forbidden => const ApiException(ForbiddenFailure()),
        FriendActionFailure.conflict => const ApiException(ConflictFailure()),
        FriendActionFailure.expired => const ApiException(NotFoundFailure()),
        FriendActionFailure.invalid => const ApiException(ValidationFailure()),
        FriendActionFailure.unavailable => const ApiException(ServerFailure()),
        FriendActionFailure.error => const ApiException(
          MalformedResponseFailure(),
        ),
      };
    }
    final item = pending.firstWhere(
      (entry) => entry.friendship.id == friendshipId,
      orElse: () => friendshipItem(friendshipId),
    );
    final decided = item.friendship.copyWith(
      status: status,
      shadowConsent: shadowConsent ?? item.friendship.shadowConsent,
    );
    pending = [
      for (final entry in pending)
        if (entry.friendship.id == friendshipId)
          entry.copyWith(friendship: decided)
        else
          entry,
    ];
    if (status == 'accepted') {
      accepted = [...accepted, item.copyWith(friendship: decided)];
    }
    return decided;
  }
}

/// An in-memory [FriendsCache] so a widget test never touches preferences.
class FakeFriendsCache implements FriendsCache {
  FakeFriendsCache({
    this.accepted,
    this.blocked,
    this.pending,
    this.groups,
    this.invites,
    this.blocks,
  });

  FriendshipPage? accepted;
  FriendshipPage? blocked;
  FriendshipPage? pending;
  FriendGroupPage? groups;
  final Map<String, FriendGroupMemberPage> groupMembers = {};
  InvitePage? invites;
  BlockPage? blocks;
  int reads = 0;
  int writes = 0;

  @override
  Future<FriendshipPage?> readFriendships(String status) async {
    reads++;
    return switch (status) {
      'accepted' => accepted,
      'blocked' => blocked,
      _ => pending,
    };
  }

  @override
  Future<void> writeFriendships(String status, FriendshipPage page) async {
    writes++;
    switch (status) {
      case 'accepted':
        accepted = page;
      case 'blocked':
        blocked = page;
      default:
        pending = page;
    }
  }

  @override
  Future<BlockPage?> readBlocks() async {
    reads++;
    return blocks;
  }

  @override
  Future<void> writeBlocks(BlockPage page) async {
    writes++;
    blocks = page;
  }

  @override
  Future<FriendGroupPage?> readGroups() async {
    reads++;
    return groups;
  }

  @override
  Future<void> writeGroups(FriendGroupPage page) async {
    writes++;
    groups = page;
  }

  @override
  Future<FriendGroupMemberPage?> readGroupMembers(String groupId) async {
    reads++;
    return groupMembers[groupId];
  }

  @override
  Future<void> writeGroupMembers(
    String groupId,
    FriendGroupMemberPage page,
  ) async {
    writes++;
    groupMembers[groupId] = page;
  }

  @override
  Future<void> deleteGroupMembers(String groupId) async {
    writes++;
    groupMembers.remove(groupId);
  }

  @override
  Future<InvitePage?> readInvites() async {
    reads++;
    return invites;
  }

  @override
  Future<void> writeInvites(InvitePage page) async {
    writes++;
    invites = page;
  }
}
