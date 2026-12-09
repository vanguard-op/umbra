import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/friends_api.dart';
import '../data/friends_cache.dart';
import '../data/friends_models.dart';
import '../data/friends_providers.dart';
import 'friends_controller.dart';

/// One group with its memberships, which is what Screen 25's rows and counts
/// need (C-001 FriendGroup and FriendGroupMember).
class FriendGroupSummary {
  const FriendGroupSummary({required this.group, required this.members});

  final FriendGroupEntity group;
  final List<FriendGroupMemberEntity> members;

  int get memberCount => members.length;
}

/// The composed Screen 25 read.
///
/// A failed group read keeps any cached summaries on screen under the inline
/// error; [offline] marks content read from the cache, where creating a group
/// is disabled (Screen 25 Error and Offline states).
class FriendGroupsData {
  const FriendGroupsData({
    required this.summaries,
    required this.failed,
    required this.offline,
  });

  final List<FriendGroupSummary> summaries;
  final bool failed;
  final bool offline;
}

/// Screen 25's read and its create write (FEAT-005, C-001).
///
/// Memberships are read per group so each row can show its member count. A
/// failed membership read leaves the group list usable and surfaces the
/// screen's inline error.
class FriendGroupsController extends AsyncNotifier<FriendGroupsData> {
  @override
  Future<FriendGroupsData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    // Reload when the signed-in owner changes so a second account never sees
    // the previous owner's groups.
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<FriendGroupsData> _load({required bool online}) async {
    final cache = ref.read(friendsCacheProvider);

    if (!online) {
      final groups = await cache.readGroups();
      final summaries = await _fromCache(cache, groups?.items ?? const []);
      return FriendGroupsData(
        summaries: summaries,
        failed: false,
        offline: true,
      );
    }

    final api = ref.read(friendsApiProvider);
    _Section<FriendGroupPage> page;
    try {
      final loaded = await api.listFriendGroups();
      await cache.writeGroups(loaded);
      page = _Section(value: loaded, failed: false);
    } on ApiException {
      page = _Section(value: await cache.readGroups(), failed: true);
    }

    final groups = page.value?.items ?? const <FriendGroupEntity>[];
    final summaries = await Future.wait([
      for (final group in groups) _withMembers(api, cache, group),
    ]);
    final membersFailed = summaries.any((summary) => summary.failed);

    return FriendGroupsData(
      summaries: [for (final summary in summaries) summary.summary],
      failed: page.failed || membersFailed,
      offline: false,
    );
  }

  Future<_LoadedSummary> _withMembers(
    FriendsApi api,
    FriendsCache cache,
    FriendGroupEntity group,
  ) async {
    try {
      final page = await api.listAllFriendGroupMembers(group.id);
      await cache.writeGroupMembers(group.id, page);
      return _LoadedSummary(
        FriendGroupSummary(group: group, members: page.items),
        failed: false,
      );
    } on ApiException {
      final cached = await cache.readGroupMembers(group.id);
      return _LoadedSummary(
        FriendGroupSummary(group: group, members: cached?.items ?? const []),
        failed: true,
      );
    }
  }

  Future<List<FriendGroupSummary>> _fromCache(
    FriendsCache cache,
    List<FriendGroupEntity> groups,
  ) async {
    return Future.wait([
      for (final group in groups)
        cache
            .readGroupMembers(group.id)
            .then(
              (page) => FriendGroupSummary(
                group: group,
                members: page?.items ?? const [],
              ),
            ),
    ]);
  }

  /// Creates one group and inserts it with no member (Screen 25 Group name
  /// sheet, Flow 10).
  ///
  /// Throws [ApiException] so the sheet maps the failure to its own inline
  /// error. Screen 9 watches [friendsControllerProvider], so it reloads too.
  Future<FriendGroupEntity> create(String name) async {
    if (ref.read(isOnlineProvider) == false) {
      throw const ApiException(
        NetworkFailure(detail: 'The device is offline.'),
      );
    }
    final group = await ref.read(friendsApiProvider).createFriendGroup(name);
    // The list reloads when the editor returns; invalidating now keeps a
    // create started before the first read finished from being overwritten.
    ref.invalidateSelf();
    ref.invalidate(friendsControllerProvider);
    return group;
  }

  /// Retries the whole read after the Screen 25 inline error.
  Future<void> retry() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(build);
  }
}

class _Section<T> {
  const _Section({this.value, required this.failed});

  final T? value;
  final bool failed;
}

class _LoadedSummary {
  const _LoadedSummary(this.summary, {required this.failed});

  final FriendGroupSummary summary;
  final bool failed;
}

final friendGroupsControllerProvider =
    AsyncNotifierProvider<FriendGroupsController, FriendGroupsData>(
      FriendGroupsController.new,
      retry: (retryCount, error) => null,
    );
