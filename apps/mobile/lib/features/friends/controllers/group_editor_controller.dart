import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../policy/controllers/policy_controller.dart';
import '../../policy/data/policy_providers.dart';
import '../data/friends_api.dart';
import '../data/friends_cache.dart';
import '../data/friends_models.dart';
import '../data/friends_providers.dart';
import 'friend_groups_controller.dart';
import 'friends_controller.dart';

/// One membership joined to the friendship that names its person and states
/// their connection (Screen 26 Member row and Member state).
class GroupMemberView {
  const GroupMemberView({required this.member, this.friendship});

  final FriendGroupMemberEntity member;

  /// Null when no friendship row names the person any more.
  final FriendshipListItem? friendship;

  /// The person's display name, revealed only while their friendship is
  /// accepted (Screen 26 Member row). A former friend stays unnamed, so their
  /// name and user identifier never show in the group editor.
  String? get displayName =>
      connected ? friendship?.counterpart.displayName : null;

  /// True while the person is still an accepted friend.
  bool get connected => friendship?.friendship.status == 'accepted';
}

/// The composed Screen 26 read: the group, its members with connection states,
/// the accepted friends who can still join, and the rule count its delete
/// confirmation names.
class FriendGroupEditorData {
  const FriendGroupEditorData({
    this.group,
    this.groups = const [],
    this.members = const [],
    this.addable = const [],
    this.groupRuleCount,
    this.missing = false,
    this.failed = false,
    this.offline = false,
  });

  final FriendGroupEntity? group;

  /// Every group the owner has, so a rename can name a duplicate.
  final List<FriendGroupEntity> groups;
  final List<GroupMemberView> members;

  /// Accepted friends who are not in this group yet (Add member sheet).
  final List<FriendshipListItem> addable;

  /// The group-scoped rules the delete confirmation names, or null when the
  /// rule read failed and no count can be stated.
  final int? groupRuleCount;
  final bool missing;
  final bool failed;
  final bool offline;

  Set<String> get memberIds => {
    for (final member in members) member.member.userId,
  };

  FriendGroupEditorData copyWith({
    FriendGroupEntity? group,
    List<FriendGroupEntity>? groups,
    List<GroupMemberView>? members,
    List<FriendshipListItem>? addable,
    int? groupRuleCount,
    bool? missing,
    bool? failed,
    bool? offline,
  }) => FriendGroupEditorData(
    group: group ?? this.group,
    groups: groups ?? this.groups,
    members: members ?? this.members,
    addable: addable ?? this.addable,
    groupRuleCount: groupRuleCount ?? this.groupRuleCount,
    missing: missing ?? this.missing,
    failed: failed ?? this.failed,
    offline: offline ?? this.offline,
  );
}

/// The outcome of a group editor write, mapped to the screen or dialog state.
enum GroupWriteStatus { success, conflict, failure }

class GroupWriteResult {
  const GroupWriteResult._(this.status, {this.group, this.failure});

  factory GroupWriteResult.success({FriendGroupEntity? group}) =>
      GroupWriteResult._(GroupWriteStatus.success, group: group);

  factory GroupWriteResult.conflict() =>
      const GroupWriteResult._(GroupWriteStatus.conflict);

  factory GroupWriteResult.failure(ApiFailure failure) =>
      GroupWriteResult._(GroupWriteStatus.failure, failure: failure);

  final GroupWriteStatus status;
  final FriendGroupEntity? group;
  final ApiFailure? failure;
}

/// Screen 26's read and writes (FEAT-005, C-001).
///
/// The screen owns the typed name; this controller owns the group read, the
/// rename, the memberships, the delete, and the list invalidations that keep
/// Screens 9, 12, and 25 in step. One instance exists per route.
class GroupEditorController extends AsyncNotifier<FriendGroupEditorData> {
  GroupEditorController(this.groupId);

  final String groupId;

  @override
  Future<FriendGroupEditorData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    // Reload when the owner changes so a second account never edits the
    // previous owner's group.
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<FriendGroupEditorData> _load({required bool online}) async {
    final cache = ref.read(friendsCacheProvider);

    if (!online) {
      final groups = (await cache.readGroups())?.items ?? const [];
      final members =
          (await cache.readGroupMembers(groupId))?.items ?? const [];
      final friendships = await _cachedFriendships(cache);
      return _compose(
        groups: groups,
        members: members,
        friendships: friendships.items,
        groupRuleCount: null,
        failed: false,
        offline: true,
      );
    }

    final api = ref.read(friendsApiProvider);
    final groupsSection = await _readGroups(api, cache);
    final groups = groupsSection.value?.items ?? const <FriendGroupEntity>[];
    final found = groups.any((group) => group.id == groupId);
    if (!found) {
      // The list is the authority on whether the group exists; reading its
      // members would only answer 404 (C-001).
      return FriendGroupEditorData(
        groups: groups,
        missing: !groupsSection.failed,
        failed: groupsSection.failed,
        offline: false,
      );
    }

    final membersSection = await _readMembers(api, cache, groupId);
    final friendshipsSection = await _readFriendships(api, cache);
    final ruleCount = await _readGroupRuleCount();

    return _compose(
      groups: groups,
      members: membersSection.value?.items ?? const [],
      friendships: friendshipsSection.value?.items ?? const [],
      groupRuleCount: ruleCount,
      failed: groupsSection.failed || membersSection.failed,
      offline: false,
    );
  }

  FriendGroupEditorData _compose({
    required List<FriendGroupEntity> groups,
    required List<FriendGroupMemberEntity> members,
    required List<FriendshipListItem> friendships,
    required int? groupRuleCount,
    required bool failed,
    required bool offline,
  }) {
    FriendGroupEntity? group;
    for (final candidate in groups) {
      if (candidate.id == groupId) {
        group = candidate;
      }
    }
    if (group == null) {
      return FriendGroupEditorData(
        groups: groups,
        groupRuleCount: groupRuleCount,
        missing: !failed,
        failed: failed,
        offline: offline,
      );
    }

    final byUser = <String, FriendshipListItem>{};
    final accepted = <String>{};
    for (final item in friendships) {
      byUser[item.counterpart.id] = item;
      if (item.friendship.status == 'accepted') {
        accepted.add(item.counterpart.id);
      }
    }

    final memberIds = {for (final member in members) member.userId};
    final addable =
        [
          for (final item in friendships)
            if (accepted.contains(item.counterpart.id) &&
                !memberIds.contains(item.counterpart.id))
              item,
        ]..sort(
          (a, b) => a.counterpart.displayName.toLowerCase().compareTo(
            b.counterpart.displayName.toLowerCase(),
          ),
        );

    return FriendGroupEditorData(
      group: group,
      groups: groups,
      members: [
        for (final member in members)
          GroupMemberView(member: member, friendship: byUser[member.userId]),
      ],
      addable: addable,
      groupRuleCount: groupRuleCount,
      failed: failed,
      offline: offline,
    );
  }

  Future<_Section<FriendGroupPage>> _readGroups(
    FriendsApi api,
    FriendsCache cache,
  ) async {
    try {
      final page = await api.listFriendGroups();
      await cache.writeGroups(page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(value: await cache.readGroups(), failed: true);
    }
  }

  Future<_Section<FriendGroupMemberPage>> _readMembers(
    FriendsApi api,
    FriendsCache cache,
    String groupId,
  ) async {
    try {
      final page = await api.listAllFriendGroupMembers(groupId);
      await cache.writeGroupMembers(groupId, page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(
        value: await cache.readGroupMembers(groupId),
        failed: true,
      );
    }
  }

  Future<_Section<FriendshipPage>> _readFriendships(
    FriendsApi api,
    FriendsCache cache,
  ) async {
    try {
      final page = await api.listFriendships();
      await _writeFriendshipCaches(cache, page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(value: await _cachedFriendships(cache), failed: true);
    }
  }

  Future<void> _writeFriendshipCaches(
    FriendsCache cache,
    FriendshipPage page,
  ) async {
    for (final status in const ['accepted', 'blocked', 'pending']) {
      await cache.writeFriendships(
        status,
        FriendshipPage(
          items: [
            for (final item in page.items)
              if (item.friendship.status == status) item,
          ],
          nextCursor: null,
        ),
      );
    }
  }

  Future<FriendshipPage> _cachedFriendships(FriendsCache cache) async {
    final items = <FriendshipListItem>[];
    for (final status in const ['accepted', 'blocked', 'pending']) {
      final page = await cache.readFriendships(status);
      items.addAll(page?.items ?? const []);
    }
    return FriendshipPage(items: items, nextCursor: null);
  }

  /// The number of rules scoped to this group, which the delete confirmation
  /// names (FEAT-005). A failed read leaves the count null rather than
  /// claiming none.
  Future<int?> _readGroupRuleCount() async {
    try {
      final page = await ref.read(policyApiProvider).listRules();
      return page.items
          .where((rule) => rule.scopeType == 'group' && rule.scopeId == groupId)
          .length;
    } on ApiException {
      return null;
    }
  }

  /// Renames the group and refreshes every list that shows its name
  /// (FEAT-005, Screen 26 Save name).
  Future<GroupWriteResult> rename(String name) async {
    final current = state.value;
    if (current == null) {
      return GroupWriteResult.failure(
        const ServerFailure(detail: 'The group is still loading.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return GroupWriteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final renamed = await ref
          .read(friendsApiProvider)
          .renameFriendGroup(groupId, name.trim());
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(
          latest.copyWith(
            group: renamed,
            groups: [
              for (final group in latest.groups)
                if (group.id == renamed.id) renamed else group,
            ],
            failed: false,
          ),
        );
      }
      await _writeGroupCache(renamed);
      _invalidateLists();
      return GroupWriteResult.success(group: renamed);
    } on ApiException catch (error) {
      if (error.failure is ConflictFailure) {
        return GroupWriteResult.conflict();
      }
      return GroupWriteResult.failure(error.failure);
    }
  }

  /// Adds one accepted friend to the group (Screen 26 Add member sheet).
  Future<GroupWriteResult> addMember(String userId) async {
    final current = state.value;
    if (current?.group == null) {
      return GroupWriteResult.failure(
        const ServerFailure(detail: 'The group is still loading.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return GroupWriteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final member = await ref
          .read(friendsApiProvider)
          .addFriendGroupMember(groupId, userId);
      final latest = state.value;
      if (latest != null) {
        final known = latest.addable.where(
          (item) => item.counterpart.id == userId,
        );
        final item = known.isEmpty ? null : known.first;
        state = AsyncData(
          latest.copyWith(
            members: [
              ...latest.members,
              GroupMemberView(member: member, friendship: item),
            ],
            addable: [
              for (final friend in latest.addable)
                if (friend.counterpart.id != userId) friend,
            ],
            failed: false,
          ),
        );
      }
      await _writeMembersCache();
      ref.invalidate(friendGroupsControllerProvider);
      ref.invalidate(friendsControllerProvider);
      return GroupWriteResult.success();
    } on ApiException catch (error) {
      return GroupWriteResult.failure(error.failure);
    }
  }

  /// Removes one member; the group's rules stop applying to that person
  /// (FEAT-005).
  Future<GroupWriteResult> removeMember(String userId) async {
    final current = state.value;
    if (current == null) {
      return GroupWriteResult.failure(
        const ServerFailure(detail: 'The group is still loading.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return GroupWriteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    final removed = current.members.where(
      (member) => member.member.userId == userId,
    );
    try {
      await ref
          .read(friendsApiProvider)
          .removeFriendGroupMember(groupId, userId);
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(
          latest.copyWith(
            members: [
              for (final member in latest.members)
                if (member.member.userId != userId) member,
            ],
            addable:
                removed.isEmpty || removed.first.friendship == null
                      ? latest.addable
                      : [...latest.addable, removed.first.friendship!]
                  ..sort(
                    (a, b) => a.counterpart.displayName.toLowerCase().compareTo(
                      b.counterpart.displayName.toLowerCase(),
                    ),
                  ),
            failed: false,
          ),
        );
      }
      await _writeMembersCache();
      ref.invalidate(friendGroupsControllerProvider);
      ref.invalidate(friendsControllerProvider);
      return GroupWriteResult.success();
    } on ApiException catch (error) {
      return GroupWriteResult.failure(error.failure);
    }
  }

  /// Deletes the group and its memberships (Screen 26 Confirm delete group).
  ///
  /// C-001 answers 409 while a policy rule still scopes to the group, so the
  /// dialog keeps an inline explanation and stays open.
  Future<GroupWriteResult> deleteGroup() async {
    final current = state.value;
    if (current?.group == null) {
      return GroupWriteResult.failure(
        const ServerFailure(detail: 'The group is still loading.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return GroupWriteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      await ref.read(friendsApiProvider).deleteFriendGroup(groupId);
      final cache = ref.read(friendsCacheProvider);
      await cache.deleteGroupMembers(groupId);
      final groups = await cache.readGroups();
      if (groups != null) {
        await cache.writeGroups(
          FriendGroupPage(
            items: [
              for (final group in groups.items)
                if (group.id != groupId) group,
            ],
            nextCursor: null,
          ),
        );
      }
      _invalidateLists();
      return GroupWriteResult.success();
    } on ApiException catch (error) {
      if (error.failure is ConflictFailure) {
        return GroupWriteResult.conflict();
      }
      return GroupWriteResult.failure(error.failure);
    }
  }

  /// Retries the whole read after the Screen 26 inline error.
  Future<void> retry() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(build);
  }

  Future<void> _writeMembersCache() async {
    final data = state.value;
    final group = data?.group;
    if (data == null || group == null) {
      return;
    }
    await ref
        .read(friendsCacheProvider)
        .writeGroupMembers(
          groupId,
          FriendGroupMemberPage(
            items: [for (final member in data.members) member.member],
            nextCursor: null,
          ),
        );
  }

  Future<void> _writeGroupCache(FriendGroupEntity group) async {
    final cache = ref.read(friendsCacheProvider);
    final page = await cache.readGroups();
    final items = page?.items ?? const <FriendGroupEntity>[];
    final replaced = [
      for (final existing in items)
        if (existing.id == group.id) group else existing,
    ];
    final next = replaced.any((existing) => existing.id == group.id)
        ? replaced
        : [...items, group];
    await cache.writeGroups(FriendGroupPage(items: next, nextCursor: null));
  }

  /// Screens 9, 12, and 25 all render this group's name or count.
  void _invalidateLists() {
    ref.invalidate(friendGroupsControllerProvider);
    ref.invalidate(friendsControllerProvider);
    ref.invalidate(policyControllerProvider);
  }
}

class _Section<T> {
  const _Section({this.value, required this.failed});

  final T? value;
  final bool failed;
}

final groupEditorControllerProvider = AsyncNotifierProvider.autoDispose
    .family<GroupEditorController, FriendGroupEditorData, String>(
      GroupEditorController.new,
      retry: (retryCount, error) => null,
    );
