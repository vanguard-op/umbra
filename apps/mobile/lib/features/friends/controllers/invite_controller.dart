import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/friends_format.dart';
import '../data/friends_models.dart';
import '../data/friends_providers.dart';

/// The Screen 11 read and the in-memory link it creates.
///
/// The plaintext token is transport-only: C-001 returns it once, so it lives in
/// this controller's state for the life of the screen and is never written to
/// the cache, a URL, or a log. Recent invitations carry only the Invite
/// projection.
class InviteData {
  const InviteData({
    required this.invites,
    required this.invitesError,
    required this.offline,
    this.created,
    this.creating = false,
    this.createFailure,
    this.sendingEmail = false,
    this.emailFailure,
    this.sentTo,
  });

  final List<InviteEntity> invites;
  final bool invitesError;
  final bool offline;
  final InviteLinkEntity? created;
  final bool creating;
  final FriendActionFailure? createFailure;
  final bool sendingEmail;
  final FriendActionFailure? emailFailure;
  final String? sentTo;

  InviteData copyWith({
    List<InviteEntity>? invites,
    bool? invitesError,
    bool? offline,
    InviteLinkEntity? created,
    bool? creating,
    FriendActionFailure? createFailure,
    bool clearCreateFailure = false,
    bool? sendingEmail,
    FriendActionFailure? emailFailure,
    bool clearEmailFailure = false,
    String? sentTo,
    bool clearSentTo = false,
  }) {
    return InviteData(
      invites: invites ?? this.invites,
      invitesError: invitesError ?? this.invitesError,
      offline: offline ?? this.offline,
      created: created ?? this.created,
      creating: creating ?? this.creating,
      createFailure: clearCreateFailure
          ? null
          : (createFailure ?? this.createFailure),
      sendingEmail: sendingEmail ?? this.sendingEmail,
      emailFailure: clearEmailFailure
          ? null
          : (emailFailure ?? this.emailFailure),
      sentTo: clearSentTo ? null : (sentTo ?? this.sentTo),
    );
  }
}

class InviteController extends AsyncNotifier<InviteData> {
  @override
  Future<InviteData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<InviteData> _load({required bool online}) async {
    final cache = ref.read(friendsCacheProvider);
    if (!online) {
      final cached = await cache.readInvites();
      return InviteData(
        invites: cached?.items ?? const [],
        invitesError: false,
        offline: true,
      );
    }

    try {
      final page = await ref.read(friendsApiProvider).listInvites();
      await cache.writeInvites(page);
      return InviteData(
        invites: page.items,
        invitesError: false,
        offline: false,
      );
    } on ApiException {
      final cached = await cache.readInvites();
      return InviteData(
        invites: cached?.items ?? const [],
        invitesError: true,
        offline: false,
      );
    }
  }

  /// Issues a single-use invitation and keeps its one-time token in memory.
  ///
  /// Screen 11 disables the action offline, so nothing is queued; an existing
  /// link stays copyable because it is already on screen.
  Future<FriendActionFailure?> createLink() async {
    final current = state.value;
    if (current == null || current.creating) {
      return FriendActionFailure.error;
    }
    if (current.offline) {
      return FriendActionFailure.offline;
    }
    state = AsyncData(
      current.copyWith(creating: true, clearCreateFailure: true),
    );
    try {
      final link = await ref.read(friendsApiProvider).createInvite();
      final latest = state.value ?? current;
      final invites = _withInvite(latest.invites, link.invite);
      await ref
          .read(friendsCacheProvider)
          .writeInvites(InvitePage(items: invites, nextCursor: null));
      if (!ref.mounted) {
        return null;
      }
      state = AsyncData(
        latest.copyWith(created: link, invites: invites, creating: false),
      );
      return null;
    } on ApiException catch (error) {
      final failure = friendActionFailure(error.failure);
      final latest = state.value ?? current;
      if (ref.mounted) {
        state = AsyncData(
          latest.copyWith(creating: false, createFailure: failure),
        );
      }
      return failure;
    }
  }

  /// Sends an invitation by email instead of leaving the owner to share a
  /// link (`POST /v1/invites` with `invitedEmail`).
  Future<FriendActionFailure?> sendEmailInvite(String email) async {
    final trimmed = email.trim();
    if (!isValidInviteEmail(trimmed)) {
      return FriendActionFailure.invalid;
    }

    final current = state.value;
    if (current == null || current.sendingEmail) {
      return FriendActionFailure.error;
    }
    if (current.offline) {
      return FriendActionFailure.offline;
    }
    state = AsyncData(
      current.copyWith(
        sendingEmail: true,
        clearEmailFailure: true,
        clearSentTo: true,
      ),
    );
    try {
      final link = await ref
          .read(friendsApiProvider)
          .createInvite(invitedEmail: trimmed);
      final latest = state.value ?? current;
      final invites = _withInvite(latest.invites, link.invite);
      await ref
          .read(friendsCacheProvider)
          .writeInvites(InvitePage(items: invites, nextCursor: null));
      if (!ref.mounted) {
        return null;
      }
      state = AsyncData(
        latest.copyWith(invites: invites, sendingEmail: false, sentTo: trimmed),
      );
      return null;
    } on ApiException catch (error) {
      final failure = friendActionFailure(error.failure);
      final latest = state.value ?? current;
      if (ref.mounted) {
        state = AsyncData(
          latest.copyWith(sendingEmail: false, emailFailure: failure),
        );
      }
      return failure;
    }
  }

  /// Retries the recent-invitation read without discarding the link on screen.
  Future<void> retryInvites() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(friendsCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final cached = await cache.readInvites();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          invites: cached?.items ?? current.invites,
          invitesError: false,
          offline: true,
        ),
      );
      return;
    }
    try {
      final page = await ref.read(friendsApiProvider).listInvites();
      await cache.writeInvites(page);
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          invites: page.items,
          invitesError: false,
          offline: false,
        ),
      );
    } on ApiException {
      final cached = await cache.readInvites();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          invites: cached?.items ?? current.invites,
          invitesError: true,
          offline: false,
        ),
      );
    }
  }

  List<InviteEntity> _withInvite(
    List<InviteEntity> invites,
    InviteEntity invite,
  ) {
    return [
      invite,
      for (final existing in invites)
        if (existing.id != invite.id) existing,
    ];
  }
}

final inviteControllerProvider =
    AsyncNotifierProvider<InviteController, InviteData>(InviteController.new);
