import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/offline/offline_providers.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/telemetry/telemetry_event.dart';
import '../../../core/telemetry/telemetry_providers.dart';
import '../data/friends_api.dart';
import '../data/friends_cache.dart';
import '../../home/controllers/conversations_controller.dart';
import '../data/friends_models.dart';
import '../data/friends_providers.dart';
import '../../settings/data/voice_models.dart';

/// The composed Screen 9 read: accepted friends, pending request count, and
/// the groups policy scopes use.
///
/// Friends and groups are independent sections, so a failed group read leaves
/// the friend list usable and the other way around (Screen 9 Error state).
class FriendsData {
  const FriendsData({
    required this.accepted,
    required this.blocked,
    required this.pending,
    required this.groups,
    required this.groupMembers,
    required this.blocks,
    this.voices = const {},
    required this.friendsError,
    required this.groupsError,
    required this.blocksError,
    required this.offline,
    required this.loadedAt,
  });

  final List<FriendshipListItem> accepted;

  /// Friendships the graph reports as blocked; the viewer may have placed the
  /// block or received it (Screen 9 Friend row Blocked and Unavailable).
  final List<FriendshipListItem> blocked;
  final List<FriendshipListItem> pending;
  final List<FriendGroupEntity> groups;

  /// Each group's memberships, so the Screen 9 group rows carry their member
  /// counts (FEAT-005).
  final Map<String, List<FriendGroupMemberEntity>> groupMembers;
  final List<BlockEntity> blocks;

  /// Each friendship's voice override as its owner may see it, keyed by
  /// friendship id. A friend without an entry inherits the shadow voice
  /// (Screen 9 Voice badge, FEAT-013).
  final Map<String, FriendshipVoiceEntity> voices;
  final bool friendsError;
  final bool groupsError;
  final bool blocksError;
  final bool offline;
  final DateTime loadedAt;

  int get pendingCount => pending.length;

  int memberCountFor(String groupId) => groupMembers[groupId]?.length ?? 0;

  /// Accepted and blocked contacts in one list so a blocked friend still
  /// appears with its badge (Screen 9).
  List<FriendshipListItem> get contacts => [...accepted, ...blocked];

  BlockEntity? blockFor(String userId) {
    for (final block in blocks) {
      if (block.blockedUserId == userId) {
        return block;
      }
    }
    return null;
  }

  bool contactUnavailable(FriendshipListItem item) =>
      item.friendship.status == 'blocked' &&
      blockFor(item.counterpart.id) == null;

  FriendsData copyWith({
    List<FriendshipListItem>? accepted,
    List<FriendshipListItem>? blocked,
    List<FriendshipListItem>? pending,
    List<FriendGroupEntity>? groups,
    Map<String, List<FriendGroupMemberEntity>>? groupMembers,
    List<BlockEntity>? blocks,
    Map<String, FriendshipVoiceEntity>? voices,
    bool? friendsError,
    bool? groupsError,
    bool? blocksError,
    bool? offline,
    DateTime? loadedAt,
  }) {
    return FriendsData(
      accepted: accepted ?? this.accepted,
      blocked: blocked ?? this.blocked,
      pending: pending ?? this.pending,
      groups: groups ?? this.groups,
      groupMembers: groupMembers ?? this.groupMembers,
      blocks: blocks ?? this.blocks,
      voices: voices ?? this.voices,
      friendsError: friendsError ?? this.friendsError,
      groupsError: groupsError ?? this.groupsError,
      blocksError: blocksError ?? this.blocksError,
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
      final blocked = await cache.readFriendships('blocked');
      final pending = await cache.readFriendships('pending');
      final groups = await cache.readGroups();
      final blocks = await cache.readBlocks();
      final cachedGroups = groups?.items ?? const <FriendGroupEntity>[];
      return FriendsData(
        accepted: accepted?.items ?? const [],
        blocked: blocked?.items ?? const [],
        pending: pending?.items ?? const [],
        groups: cachedGroups,
        groupMembers: await _cachedGroupMembers(cache, cachedGroups),
        blocks: blocks?.items ?? const [],
        friendsError: false,
        groupsError: false,
        blocksError: false,
        offline: true,
        loadedAt: now,
      );
    }

    final api = ref.read(friendsApiProvider);
    final acceptedFuture = _readFriendships(api, cache, 'accepted');
    final blockedFuture = _readFriendships(api, cache, 'blocked');
    final pendingFuture = _readFriendships(api, cache, 'pending');
    final groupsFuture = _readGroups(api, cache);
    final blocksFuture = _readBlocks(api, cache);
    final accepted = await acceptedFuture;
    final blocked = await blockedFuture;
    final pending = await pendingFuture;
    final groups = await groupsFuture;
    final blocks = await blocksFuture;
    final groupItems = groups.value?.items ?? const <FriendGroupEntity>[];
    final members = await _readGroupMembers(api, cache, groupItems);
    final voices = await _readVoices(api, [
      ...?accepted.value?.items,
      ...?blocked.value?.items,
    ]);

    return FriendsData(
      accepted: accepted.value?.items ?? const [],
      blocked: blocked.value?.items ?? const [],
      pending: pending.value?.items ?? const [],
      groups: groupItems,
      groupMembers: members.value ?? const {},
      blocks: blocks.value?.items ?? const [],
      voices: voices,
      friendsError: accepted.failed || blocked.failed,
      groupsError: groups.failed || members.failed,
      blocksError: blocks.failed,
      offline: false,
      loadedAt: now,
    );
  }

  /// Reads every group's memberships so each Screen 9 row can show its count.
  ///
  /// A failed read keeps any cached memberships under the section's inline
  /// error; one group's failure never blocks the others.
  Future<_Section<Map<String, List<FriendGroupMemberEntity>>>>
  _readGroupMembers(
    FriendsApi api,
    FriendsCache cache,
    List<FriendGroupEntity> groups,
  ) async {
    final members = <String, List<FriendGroupMemberEntity>>{};
    var failed = false;
    await Future.wait([
      for (final group in groups)
        () async {
          try {
            final page = await api.listAllFriendGroupMembers(group.id);
            await cache.writeGroupMembers(group.id, page);
            members[group.id] = page.items;
          } on ApiException {
            failed = true;
            members[group.id] =
                (await cache.readGroupMembers(group.id))?.items ?? const [];
          }
        }(),
    ]);
    return _Section(value: members, failed: failed);
  }

  Future<Map<String, List<FriendGroupMemberEntity>>> _cachedGroupMembers(
    FriendsCache cache,
    List<FriendGroupEntity> groups,
  ) async {
    final members = <String, List<FriendGroupMemberEntity>>{};
    for (final group in groups) {
      members[group.id] =
          (await cache.readGroupMembers(group.id))?.items ?? const [];
    }
    return members;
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

  /// Reads each friend's voice override so the row can carry its badge.
  ///
  /// C-001 exposes the override per friendship and answers 404 when the friend
  /// inherits the shadow voice, so an absent entry is the normal Inherit case.
  /// A failed read only drops that row's badge; it never fails the friend list.
  Future<Map<String, FriendshipVoiceEntity>> _readVoices(
    FriendsApi api,
    List<FriendshipListItem> items,
  ) async {
    final voices = <String, FriendshipVoiceEntity>{};
    await Future.wait([
      for (final item in items)
        () async {
          try {
            final voice = await api.getFriendshipVoice(item.friendship.id);
            if (voice != null) {
              voices[item.friendship.id] = voice;
            }
          } on ApiException {
            // The badge is supporting information; a failed read leaves the
            // row in its declared consent focus without a voice label.
          }
        }(),
    ]);
    return voices;
  }

  Future<_Section<BlockPage>> _readBlocks(
    FriendsApi api,
    FriendsCache cache,
  ) async {
    try {
      final page = await api.listBlocks();
      await cache.writeBlocks(page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(value: await cache.readBlocks(), failed: true);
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
      final blocked = await cache.readFriendships('blocked');
      final pending = await cache.readFriendships('pending');
      final blocks = await cache.readBlocks();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          accepted: accepted?.items ?? current.accepted,
          blocked: blocked?.items ?? current.blocked,
          pending: pending?.items ?? current.pending,
          blocks: blocks?.items ?? current.blocks,
          friendsError: false,
          blocksError: false,
          offline: true,
        ),
      );
      return;
    }
    final api = ref.read(friendsApiProvider);
    final accepted = await _readFriendships(api, cache, 'accepted');
    final blocked = await _readFriendships(api, cache, 'blocked');
    final pending = await _readFriendships(api, cache, 'pending');
    final blocks = await _readBlocks(api, cache);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        accepted: accepted.value?.items ?? current.accepted,
        blocked: blocked.value?.items ?? current.blocked,
        pending: pending.value?.items ?? current.pending,
        blocks: blocks.value?.items ?? current.blocks,
        friendsError: accepted.failed || blocked.failed,
        blocksError: blocks.failed,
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
      final items = groups?.items ?? current.groups;
      final members = await _cachedGroupMembers(cache, items);
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          groups: items,
          groupMembers: members,
          groupsError: false,
          offline: true,
        ),
      );
      return;
    }
    final section = await _readGroups(ref.read(friendsApiProvider), cache);
    final items = section.value?.items ?? current.groups;
    final members = await _readGroupMembers(
      ref.read(friendsApiProvider),
      cache,
      items,
    );
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        groups: items,
        groupMembers: members.value ?? const {},
        groupsError: section.failed || members.failed,
        offline: false,
      ),
    );
  }

  /// Blocks one person (Screen 9 Block confirmation, FEAT-010). The block
  /// supersedes consent, so the row reads as blocked and any open thread
  /// becomes read-only.
  Future<FriendsWriteResult> blockFriend({required String userId}) async {
    final current = state.value;
    if (current == null) {
      return FriendsWriteResult.failure(
        const ServerFailure(detail: 'Friends are still loading.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return FriendsWriteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final block = await ref.read(friendsApiProvider).createBlock(userId);
      final latest = state.value;
      if (latest != null) {
        final blockedItem = _moveToBlocked(latest, userId);
        final next = latest.copyWith(
          accepted: [
            for (final item in latest.accepted)
              if (item.counterpart.id != userId) item,
          ],
          blocked: blockedItem == null
              ? latest.blocked
              : [...latest.blocked, blockedItem],
          blocks: [...latest.blocks, block],
          friendsError: false,
        );
        state = AsyncData(next);
        await _writeCaches(next);
      }
      return FriendsWriteResult.success();
    } on ApiException catch (error) {
      return FriendsWriteResult.failure(error.failure);
    }
  }

  /// Removes the viewer's block. The friendship returns with consent none and
  /// the thread stays read-only until consent is granted again (FEAT-010).
  Future<FriendsWriteResult> unblockFriend({required String blockId}) async {
    final current = state.value;
    if (current == null) {
      return FriendsWriteResult.failure(
        const ServerFailure(detail: 'Friends are still loading.'),
      );
    }
    BlockEntity? block;
    for (final item in current.blocks) {
      if (item.id == blockId) {
        block = item;
      }
    }
    if (block == null) {
      return FriendsWriteResult.failure(
        const NotFoundFailure(detail: 'No block matches that friend.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return FriendsWriteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    final blockedUserId = block.blockedUserId;
    try {
      await ref.read(friendsApiProvider).deleteBlock(blockId);
      final latest = state.value;
      if (latest != null) {
        final restored = _restoreFromBlocked(latest, blockedUserId);
        final next = latest.copyWith(
          blocked: [
            for (final item in latest.blocked)
              if (item.counterpart.id != blockedUserId) item,
          ],
          accepted: restored == null
              ? latest.accepted
              : [...latest.accepted, restored],
          blocks: [
            for (final item in latest.blocks)
              if (item.id != blockId) item,
          ],
          friendsError: false,
        );
        state = AsyncData(next);
        await _writeCaches(next);
      }
      return FriendsWriteResult.success();
    } on ApiException catch (error) {
      return FriendsWriteResult.failure(error.failure);
    }
  }

  /// Changes the shadow-consent scope the owner granted (Screen 9 Consent
  /// scope sheet; FEAT-003).
  ///
  /// Only the addressee granted consent, so the row menu offers this control to
  /// that owner alone. Offline, the change joins the outbox and the badge shows
  /// the chosen scope while the sheet says the server has not applied it yet
  /// (mobile area rules).
  Future<FriendsWriteResult> changeConsent({
    required String friendshipId,
    required String shadowConsent,
  }) async {
    final current = state.value;
    if (current == null) {
      return FriendsWriteResult.failure(
        const ServerFailure(detail: 'Friends are still loading.'),
      );
    }
    FriendshipListItem? item;
    for (final candidate in current.accepted) {
      if (candidate.friendship.id == friendshipId) {
        item = candidate;
      }
    }
    if (item == null) {
      return FriendsWriteResult.failure(
        const NotFoundFailure(detail: 'No accepted friendship matches.'),
      );
    }

    final path = '/v1/friendships/${Uri.encodeComponent(friendshipId)}';
    if (ref.read(isOnlineProvider) == false) {
      await ref
          .read(outboxControllerProvider.notifier)
          .enqueue(
            method: 'PATCH',
            path: path,
            body: {'shadowConsent': shadowConsent},
          );
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          accepted: _replaceConsent(
            latest.accepted,
            friendshipId,
            shadowConsent,
          ),
          friendsError: false,
        );
        state = AsyncData(next);
        await _writeCaches(next);
      }
      if (shadowConsent == 'none') {
        // None closes every open thread, so the Conversations list may hold a
        // stale active row until it reads again (Screen 7 Thread row Ended).
        ref.invalidate(conversationsControllerProvider);
      }
      return FriendsWriteResult.queued();
    }

    try {
      final updated = await ref
          .read(friendsApiProvider)
          .updateConsent(friendshipId, shadowConsent: shadowConsent);
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          accepted: _replaceFriendship(latest.accepted, updated),
          friendsError: false,
        );
        state = AsyncData(next);
        await _writeCaches(next);
      }
      if (shadowConsent == 'none') {
        // None closes every open thread, so the Conversations list may hold a
        // stale active row until it reads again (Screen 7 Thread row Ended).
        ref.invalidate(conversationsControllerProvider);
      }
      return FriendsWriteResult.success();
    } on ApiException catch (error) {
      return FriendsWriteResult.failure(error.failure);
    }
  }

  /// Saves a voice override for one friend (Screen 9 Save voice, FEAT-013).
  ///
  /// The override applies to replies to this friend only and never changes the
  /// shadow voice or the other participant's override. EVT-038 carries the
  /// scope and the resulting preset.
  Future<FriendsWriteResult> saveFriendshipVoice({
    required String friendshipId,
    required VoiceSettings voice,
  }) async {
    final current = state.value;
    if (current == null) {
      return FriendsWriteResult.failure(
        const ServerFailure(detail: 'Friends are still loading.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return FriendsWriteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final saved = await ref
          .read(friendsApiProvider)
          .putFriendshipVoice(friendshipId, voice);
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          voices: {...latest.voices, friendshipId: saved},
        );
        state = AsyncData(next);
      }
      ref
          .read(telemetryClientProvider)
          .track(
            TelemetryEvents.voiceUpdated,
            properties: {'scope': 'friendship', 'tone': saved.tone},
          );
      return FriendsWriteResult.success();
    } on ApiException catch (error) {
      return FriendsWriteResult.failure(error.failure);
    }
  }

  /// Removes one friend's voice override so later replies use the shadow voice
  /// (Screen 9 Use my default, FEAT-013).
  Future<FriendsWriteResult> removeFriendshipVoice(String friendshipId) async {
    final current = state.value;
    if (current == null) {
      return FriendsWriteResult.failure(
        const ServerFailure(detail: 'Friends are still loading.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return FriendsWriteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      await ref.read(friendsApiProvider).deleteFriendshipVoice(friendshipId);
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          voices: {
            for (final entry in latest.voices.entries)
              if (entry.key != friendshipId) entry.key: entry.value,
          },
        );
        state = AsyncData(next);
      }
      return FriendsWriteResult.success();
    } on ApiException catch (error) {
      return FriendsWriteResult.failure(error.failure);
    }
  }

  /// Removes the friendship for either owner (Screen 9 Remove friend
  /// confirmation; FEAT-003, Flow 9).
  ///
  /// The server closes the open threads and lapses the pending approvals; the
  /// contact leaves the Friends list and no notification is sent. Removal is
  /// not queued, so an offline attempt leaves the friendship accepted and the
  /// dialog reports the failure.
  Future<FriendsWriteResult> removeFriend({
    required String friendshipId,
  }) async {
    final current = state.value;
    if (current == null) {
      return FriendsWriteResult.failure(
        const ServerFailure(detail: 'Friends are still loading.'),
      );
    }
    var found = false;
    for (final item in [...current.accepted, ...current.blocked]) {
      if (item.friendship.id == friendshipId) {
        found = true;
      }
    }
    if (!found) {
      return FriendsWriteResult.failure(
        const NotFoundFailure(detail: 'No friendship matches.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return FriendsWriteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      await ref.read(friendsApiProvider).revokeFriendship(friendshipId);
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          accepted: [
            for (final item in latest.accepted)
              if (item.friendship.id != friendshipId) item,
          ],
          blocked: [
            for (final item in latest.blocked)
              if (item.friendship.id != friendshipId) item,
          ],
          friendsError: false,
        );
        state = AsyncData(next);
        await _writeCaches(next);
      }
      // A removed friendship closes its open threads, so the Conversations
      // list must read the closed rows again (Screen 7 Thread row Ended).
      ref.invalidate(conversationsControllerProvider);
      // EVT-037 records the revocation without naming either person.
      ref
          .read(telemetryClientProvider)
          .track(TelemetryEvents.friendshipRevoked);
      return FriendsWriteResult.success();
    } on ApiException catch (error) {
      return FriendsWriteResult.failure(error.failure);
    }
  }

  List<FriendshipListItem> _replaceConsent(
    List<FriendshipListItem> items,
    String friendshipId,
    String shadowConsent,
  ) {
    return [
      for (final item in items)
        if (item.friendship.id == friendshipId)
          item.copyWith(
            friendship: item.friendship.copyWith(shadowConsent: shadowConsent),
          )
        else
          item,
    ];
  }

  List<FriendshipListItem> _replaceFriendship(
    List<FriendshipListItem> items,
    FriendshipEntity friendship,
  ) {
    return [
      for (final item in items)
        if (item.friendship.id == friendship.id)
          item.copyWith(friendship: friendship)
        else
          item,
    ];
  }

  /// Finds the accepted row for a person and returns it as a blocked row with
  /// consent none and status blocked.
  FriendshipListItem? _moveToBlocked(FriendsData data, String userId) {
    for (final item in data.accepted) {
      if (item.counterpart.id == userId) {
        return item.copyWith(
          friendship: item.friendship.copyWith(
            status: 'blocked',
            shadowConsent: 'none',
          ),
        );
      }
    }
    return null;
  }

  /// Finds the blocked row for a person and returns it as accepted with
  /// consent none so the thread stays read-only until consent is granted.
  FriendshipListItem? _restoreFromBlocked(FriendsData data, String userId) {
    for (final item in data.blocked) {
      if (item.counterpart.id == userId) {
        return item.copyWith(
          friendship: item.friendship.copyWith(
            status: 'accepted',
            shadowConsent: 'none',
          ),
        );
      }
    }
    return null;
  }

  Future<void> _writeCaches(FriendsData data) async {
    final cache = ref.read(friendsCacheProvider);
    await cache.writeFriendships(
      'accepted',
      FriendshipPage(items: data.accepted, nextCursor: null),
    );
    await cache.writeFriendships(
      'blocked',
      FriendshipPage(items: data.blocked, nextCursor: null),
    );
    await cache.writeBlocks(BlockPage(items: data.blocks, nextCursor: null));
  }
}

/// The outcome of a friend-row write, mapped to the row or dialog state.
enum FriendsWriteStatus { success, queued, failure }

class FriendsWriteResult {
  const FriendsWriteResult._(this.status, {this.failure});

  factory FriendsWriteResult.success() =>
      const FriendsWriteResult._(FriendsWriteStatus.success);

  factory FriendsWriteResult.queued() =>
      const FriendsWriteResult._(FriendsWriteStatus.queued);

  factory FriendsWriteResult.failure(ApiFailure failure) =>
      FriendsWriteResult._(FriendsWriteStatus.failure, failure: failure);

  final FriendsWriteStatus status;
  final ApiFailure? failure;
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
