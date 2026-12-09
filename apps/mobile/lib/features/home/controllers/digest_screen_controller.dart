import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/telemetry/telemetry_event.dart';
import '../../../core/telemetry/telemetry_providers.dart';
import '../data/digest_models.dart';
import '../data/digest_schedule.dart';
import '../data/home_api.dart';
import '../data/home_providers.dart';

/// The order the digest lists its categories: the approvals still waiting own
/// the screen, then resolved threads, executed actions, and unfinished work
/// (FEAT-012, Screen 27).
const digestCategoryOrder = <String>[
  'pending_approval',
  'resolved_thread',
  'executed_action',
  'unfinished',
];

/// One digest with the live target detail every row paints, plus the earlier
/// digests the selector offers (Screen 27).
class DigestScreenData {
  const DigestScreenData({
    required this.digest,
    required this.earlier,
    required this.rows,
    required this.preference,
    required this.emptyDay,
    required this.offline,
    required this.failed,
    required this.loadedAt,
  });

  /// The digest on screen; null before the first digest or when none loaded.
  final DigestView? digest;

  /// The owner's other digests, newest first (Screen 27 Earlier digests).
  final List<DigestView> earlier;
  final List<DigestRow> rows;
  final DigestPreference preference;

  /// The last period held no activity, so the screen shows the Empty day
  /// headline beside the last digest (Screen 27 Empty day).
  final bool emptyDay;

  /// The content comes from the cached snapshot and delivery may be stale.
  final bool offline;

  /// The live read failed; cached content may still be visible with a retry.
  final bool failed;
  final DateTime loadedAt;

  bool get hasEarlier => earlier.isNotEmpty;
  bool get held => digest?.held ?? false;
  bool get buildFailed => digest?.failed ?? false;
  bool get grouped => digest?.grouped ?? false;
}

/// Reads Screen 27's digest, its live rows, and the earlier-digest page.
///
/// The family key is the digest identifier from the route, so a deep link to a
/// notification's period and a tap on an earlier digest each build the read for
/// that digest. A null key opens the newest digest.
class DigestController extends AsyncNotifier<DigestScreenData> {
  DigestController(this._digestId);

  final String? _digestId;

  /// One view event per screen open, however many times the read rebuilds
  /// (EVT-031 `digest_viewed`).
  bool _trackedView = false;

  @override
  Future<DigestScreenData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    // Reload when the owner changes so a second account never sees the
    // previous owner's cached digest.
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<DigestScreenData> _load({required bool online}) async {
    final cache = ref.read(homeCacheProvider);
    final now = ref.read(homeNowProvider);

    if (!online) {
      final cached = await cache.readDigestScreen();
      if (cached == null) {
        return DigestScreenData(
          digest: null,
          earlier: const [],
          rows: const [],
          preference: const DigestPreference(),
          emptyDay: false,
          offline: true,
          failed: false,
          loadedAt: now,
        );
      }
      final data = _fromSnapshot(cached, offline: true, failed: false);
      _trackView(data);
      return data;
    }

    final api = ref.read(homeApiProvider);
    final user = ref.read(sessionStateProvider).value?.user;
    try {
      final page = await api.listDigests(limit: 10);
      DigestPreference preference;
      try {
        preference = await api.getDigestPreference() ??
            const DigestPreference();
      } on ApiException {
        final cached = await cache.readDigestScreen();
        preference = cached?.preference ?? const DigestPreference();
      }

      final selected = await _selectDigest(api, page.items);
      final earlier = [
        for (final digest in page.items)
          if (digest.id != selected?.id) digest,
      ];

      var rows = const <DigestRow>[];
      var emptyDay = false;
      if (selected != null && !selected.failed) {
        rows = await _resolveRows(api, selected, user?.id);
        final latest = page.items.isEmpty ? null : page.items.first;
        if (latest != null && latest.id == selected.id) {
          emptyDay = isDigestEmptyDay(
            now: now,
            latestPeriodEnd: selected.periodEnd,
            digestHour: preference.digestHour,
            timeZone: user?.timeZone ?? 'Etc/UTC',
          );
        }
      }

      final snapshot = DigestScreenSnapshot(
        digest: selected,
        earlier: earlier,
        rows: rows,
        preference: preference,
        emptyDay: emptyDay,
        loadedAt: now,
      );
      await cache.writeDigestScreen(snapshot);
      final data = _fromSnapshot(snapshot, offline: false, failed: false);
      _trackView(data);
      return data;
    } on ApiException {
      final cached = await cache.readDigestScreen();
      if (cached == null) {
        return DigestScreenData(
          digest: null,
          earlier: const [],
          rows: const [],
          preference: const DigestPreference(),
          emptyDay: false,
          offline: false,
          failed: true,
          loadedAt: now,
        );
      }
      final data = _fromSnapshot(cached, offline: false, failed: true);
      _trackView(data);
      return data;
    }
  }

  /// Picks the digest the route names, or the newest one.
  ///
  /// A digest older than the first page is read directly. A 404 means the
  /// digest expired or is gone; the screen then shows its empty state.
  Future<DigestView?> _selectDigest(
    HomeApi api,
    List<DigestView> page,
  ) async {
    final id = _digestId;
    if (id == null || id.isEmpty) {
      return page.isEmpty ? null : page.first;
    }
    for (final digest in page) {
      if (digest.id == id) {
        return digest;
      }
    }
    try {
      return await api.getDigest(id);
    } on ApiException catch (error) {
      if (error.failure is NotFoundFailure) {
        return null;
      }
      rethrow;
    }
  }

  /// Reads every item's live target in parallel.
  Future<List<DigestRow>> _resolveRows(
    HomeApi api,
    DigestView digest,
    String? ownerUserId,
  ) async {
    final items = sortedDigestItems(digest.items);
    return Future.wait([
      for (final item in items) _resolveItem(api, item, ownerUserId),
    ]);
  }

  Future<DigestRow> _resolveItem(
    HomeApi api,
    DigestItem item,
    String? ownerUserId,
  ) async {
    try {
      if (item.targetType == 'thread') {
        final thread = await api.getDigestThread(item.targetId);
        return DigestRow(
          item: item,
          state: DigestRowState.ready,
          name: _otherParticipant(thread, ownerUserId),
          threadKind: thread.kind,
          threadStatus: thread.status,
          threadPauseCauses: thread.pauseCauses,
        );
      }
      final action = await api.getDigestAction(item.targetId);
      return DigestRow(
        item: item,
        state: DigestRowState.ready,
        actionDescription: action.description,
        targetService: action.targetService,
        actionStatus: action.status,
        failureReason: action.failureReason,
      );
    } on ApiException catch (error) {
      return DigestRow(
        item: item,
        state: error.failure is NotFoundFailure
            ? DigestRowState.gone
            : DigestRowState.failed,
      );
    }
  }

  String? _otherParticipant(DigestThreadDetail thread, String? ownerUserId) {
    if (thread.kind == 'owner_shadow') {
      return thread.shadowNames.isEmpty ? null : thread.shadowNames.first;
    }
    for (final user in thread.users) {
      if (user.id != ownerUserId) {
        return user.displayName;
      }
    }
    return thread.users.isEmpty ? null : thread.users.first.displayName;
  }

  DigestScreenData _fromSnapshot(
    DigestScreenSnapshot snapshot, {
    required bool offline,
    required bool failed,
  }) {
    return DigestScreenData(
      digest: snapshot.digest,
      earlier: snapshot.earlier,
      rows: snapshot.rows,
      preference: snapshot.preference,
      emptyDay: snapshot.emptyDay,
      offline: offline,
      failed: failed,
      loadedAt: snapshot.loadedAt,
    );
  }

  /// Emits EVT-031 once for this screen open when the owner has a digest hour.
  void _trackView(DigestScreenData data) {
    if (_trackedView || data.digest == null) {
      return;
    }
    final hour = data.preference.digestHour;
    if (hour == null) {
      return;
    }
    _trackedView = true;
    ref.read(telemetryClientProvider).track(
      TelemetryEvents.digestViewed,
      properties: {'digestHour': hour},
    );
  }

  /// Reloads after a failed read, keeping the screen's inline retry.
  Future<void> retry() async {
    state = const AsyncLoading();
    final next = await AsyncValue.guard(
      () => _load(online: ref.read(isOnlineProvider) != false),
    );
    if (!ref.mounted) {
      return;
    }
    state = next;
  }

  /// Asks the server to rebuild the latest failed digest, then reloads
  /// (Screen 27 Failed, C-001 `POST /v1/digests/retry`).
  Future<void> rebuild() async {
    if (ref.read(isOnlineProvider) == false) {
      return;
    }
    try {
      await ref.read(homeApiProvider).retryDigest();
    } on ApiException {
      // The notice already names the failed build; a rejected rebuild keeps
      // the screen on that notice so Retry stays available.
      return;
    }
    await retry();
  }
}

/// Digests list pending approvals oldest first and the other categories
/// newest first (FEAT-012); a stale approval therefore leads its category.
List<DigestItem> sortedDigestItems(Iterable<DigestItem> items) {
  final sorted = items.toList();
  sorted.sort((first, second) {
    final firstRank = _categoryRank(first.category);
    final secondRank = _categoryRank(second.category);
    if (firstRank != secondRank) {
      return firstRank.compareTo(secondRank);
    }
    if (first.category == 'pending_approval') {
      return first.occurredAt.compareTo(second.occurredAt);
    }
    return second.occurredAt.compareTo(first.occurredAt);
  });
  return sorted;
}

int _categoryRank(String category) {
  final index = digestCategoryOrder.indexOf(category);
  return index < 0 ? digestCategoryOrder.length : index;
}

final digestScreenControllerProvider = AsyncNotifierProvider.autoDispose
    .family<DigestController, DigestScreenData, String?>(
      DigestController.new,
      // The screen owns its retry control; an automatic provider retry would
      // hide the declared inline error behind a loading skeleton.
      retry: (retryCount, error) => null,
    );
