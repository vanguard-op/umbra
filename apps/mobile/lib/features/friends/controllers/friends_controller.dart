import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/friends_api.dart';
import '../data/friends_cache.dart';
import '../data/friends_models.dart';
import '../data/friends_providers.dart';

/// The composed Screen 9 read: accepted friends, pending request count, and
/// the groups policy scopes use.
///
/// Friends and groups are independent sections, so a failed group read leaves
/// the friend list usable and the other way around (Screen 9 Error state).
class FriendsData {
  const FriendsData({
    required this.accepted,
    required this.pending,
    required this.groups,
    required this.friendsError,
    required this.groupsError,
    required this.offline,
    required this.loadedAt,
  });

  final List<FriendshipListItem> accepted;
  final List<FriendshipListItem> pending;
  final List<FriendGroupEntity> groups;
  final bool friendsError;
  final bool groupsError;
  final bool offline;
  final DateTime loadedAt;

  int get pendingCount => pending.length;

  FriendsData copyWith({
    List<FriendshipListItem>? accepted,
    List<FriendshipListItem>? pending,
    List<FriendGroupEntity>? groups,
    bool? friendsError,
    bool? groupsError,
    bool? offline,
    DateTime? loadedAt,
  }) {
    return FriendsData(
      accepted: accepted ?? this.accepted,
      pending: pending ?? this.pending,
      groups: groups ?? this.groups,
      friendsError: friendsError ?? this.friendsError,
      groupsError: groupsError ?? this.groupsError,
      offline: offline ?? this.offline,
      loadedAt: loadedAt ?? this.loadedAt,
    );
  }
}

class FriendsController extends AsyncNotifier<FriendsData> {
  @override
  Future<FriendsData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    // Reload when the signed-in owner changes so a second account never sees
    // the previous owner's cached friend list.
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<FriendsData> _load({required bool online}) async {
    final cache = ref.read(friendsCacheProvider);
    final now = ref.read(friendsNowProvider);

    if (!online) {
      final accepted = await cache.readFriendships('accepted');
      final pending = await cache.readFriendships('pending');
      final groups = await cache.readGroups();
      return FriendsData(
        accepted: accepted?.items ?? const [],
        pending: pending?.items ?? const [],
        groups: groups?.items ?? const [],
        friendsError: false,
        groupsError: false,
        offline: true,
        loadedAt: now,
      );
    }

    final api = ref.read(friendsApiProvider);
    final acceptedFuture = _readFriendships(api, cache, 'accepted');
    final pendingFuture = _readFriendships(api, cache, 'pending');
    final groupsFuture = _readGroups(api, cache);
    final accepted = await acceptedFuture;
    final pending = await pendingFuture;
    final groups = await groupsFuture;

    return FriendsData(
      accepted: accepted.value?.items ?? const [],
      pending: pending.value?.items ?? const [],
      groups: groups.value?.items ?? const [],
      friendsError: accepted.failed || pending.failed,
      groupsError: groups.failed,
      offline: false,
      loadedAt: now,
    );
  }

  Future<_Section<FriendshipPage>> _readFriendships(
    FriendsApi api,
    FriendsCache cache,
    String status,
  ) async {
    try {
      final page = await api.listFriendships(status: status);
      await cache.writeFriendships(status, page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(value: await cache.readFriendships(status), failed: true);
    }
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

  /// Retries only the friend list, leaving the group section in place.
  Future<void> retryFriends() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(friendsCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final accepted = await cache.readFriendships('accepted');
      final pending = await cache.readFriendships('pending');
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          accepted: accepted?.items ?? current.accepted,
          pending: pending?.items ?? current.pending,
          friendsError: false,
          offline: true,
        ),
      );
      return;
    }
    final api = ref.read(friendsApiProvider);
    final accepted = await _readFriendships(api, cache, 'accepted');
    final pending = await _readFriendships(api, cache, 'pending');
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        accepted: accepted.value?.items ?? current.accepted,
        pending: pending.value?.items ?? current.pending,
        friendsError: accepted.failed || pending.failed,
        offline: false,
      ),
    );
  }

  /// Retries only the group section, leaving the friend list usable.
  Future<void> retryGroups() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(friendsCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final groups = await cache.readGroups();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          groups: groups?.items ?? current.groups,
          groupsError: false,
          offline: true,
        ),
      );
      return;
    }
    final section = await _readGroups(ref.read(friendsApiProvider), cache);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        groups: section.value?.items ?? current.groups,
        groupsError: section.failed,
        offline: false,
      ),
    );
  }
}

class _Section<T> {
  const _Section({required this.value, required this.failed});

  final T? value;
  final bool failed;
}

final friendsControllerProvider =
    AsyncNotifierProvider<FriendsController, FriendsData>(
      FriendsController.new,
    );
