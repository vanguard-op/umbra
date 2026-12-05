import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/friends_format.dart';
import '../data/friends_models.dart';
import '../data/friends_providers.dart';
import 'friends_controller.dart';

/// The Screen 10 read: every pending friendship, with the owner's id so the
/// screen can tell an incoming request (the owner decides) from one the owner
/// sent (the other side decides).
class FriendRequestsData {
  const FriendRequestsData({
    required this.pending,
    required this.currentUserId,
    required this.error,
    required this.offline,
    this.decidingId,
  });

  final List<FriendshipListItem> pending;
  final String currentUserId;
  final bool error;
  final bool offline;
  final String? decidingId;

  List<FriendshipListItem> get incoming => [
    for (final item in pending)
      if (item.friendship.addresseeId == currentUserId) item,
  ];

  List<FriendshipListItem> get outgoing => [
    for (final item in pending)
      if (item.friendship.addresseeId != currentUserId) item,
  ];

  FriendRequestsData copyWith({
    List<FriendshipListItem>? pending,
    String? currentUserId,
    bool? error,
    bool? offline,
    String? decidingId,
    bool clearDeciding = false,
  }) {
    return FriendRequestsData(
      pending: pending ?? this.pending,
      currentUserId: currentUserId ?? this.currentUserId,
      error: error ?? this.error,
      offline: offline ?? this.offline,
      decidingId: clearDeciding ? null : (decidingId ?? this.decidingId),
    );
  }
}

class FriendRequestsController extends AsyncNotifier<FriendRequestsData> {
  @override
  Future<FriendRequestsData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    final userId = ref.watch(sessionStateProvider).value?.user?.id ?? '';
    return _load(online: online, userId: userId);
  }

  Future<FriendRequestsData> _load({
    required bool online,
    required String userId,
  }) async {
    final cache = ref.read(friendsCacheProvider);
    if (!online) {
      final pending = await cache.readFriendships('pending');
      return FriendRequestsData(
        pending: pending?.items ?? const [],
        currentUserId: userId,
        error: false,
        offline: true,
      );
    }

    try {
      final page = await ref
          .read(friendsApiProvider)
          .listFriendships(status: 'pending');
      await cache.writeFriendships('pending', page);
      return FriendRequestsData(
        pending: page.items,
        currentUserId: userId,
        error: false,
        offline: false,
      );
    } on ApiException {
      final pending = await cache.readFriendships('pending');
      return FriendRequestsData(
        pending: pending?.items ?? const [],
        currentUserId: userId,
        error: true,
        offline: false,
      );
    }
  }

  /// Accepts a pending request with the chosen consent scope.
  ///
  /// Returns null on success, or the typed failure the card maps to its own
  /// sentence. Screen 10 disables the write offline, so no request is queued.
  Future<FriendActionFailure?> accept(
    String friendshipId,
    String shadowConsent,
  ) async {
    return _decide(
      friendshipId,
      status: 'accepted',
      shadowConsent: shadowConsent,
    );
  }

  /// Declines a pending request without giving a reason (FEAT-003).
  Future<FriendActionFailure?> decline(String friendshipId) async {
    return _decide(friendshipId, status: 'declined');
  }

  Future<FriendActionFailure?> _decide(
    String friendshipId, {
    required String status,
    String? shadowConsent,
  }) async {
    final current = state.value;
    if (current == null || current.decidingId != null) {
      return FriendActionFailure.error;
    }
    state = AsyncData(current.copyWith(decidingId: friendshipId));

    try {
      await ref
          .read(friendsApiProvider)
          .decideFriendship(
            friendshipId,
            status: status,
            shadowConsent: shadowConsent,
          );
      await _remove(friendshipId);
      // The accepted friend and the request count on Screen 9 are now stale.
      ref.invalidate(friendsControllerProvider);
      return null;
    } on ApiException catch (error) {
      final failure = friendActionFailure(error.failure);
      if (failure == FriendActionFailure.conflict) {
        // Another device already decided this request; remove it so the screen
        // stops offering a decision that can no longer land.
        await _remove(friendshipId);
        ref.invalidate(friendsControllerProvider);
      }
      return failure;
    } finally {
      final latest = state.value;
      if (latest != null && ref.mounted) {
        state = AsyncData(latest.copyWith(clearDeciding: true));
      }
    }
  }

  Future<void> _remove(String friendshipId) async {
    final latest = state.value;
    if (latest == null) {
      return;
    }
    final remaining = [
      for (final item in latest.pending)
        if (item.friendship.id != friendshipId) item,
    ];
    final page = FriendshipPage(items: remaining, nextCursor: null);
    await ref.read(friendsCacheProvider).writeFriendships('pending', page);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(latest.copyWith(pending: remaining));
  }
}

final friendRequestsControllerProvider =
    AsyncNotifierProvider<FriendRequestsController, FriendRequestsData>(
      FriendRequestsController.new,
    );
