import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../memory/data/memory_models.dart';
import '../data/home_api.dart';
import '../data/home_cache.dart';
import '../data/home_digest.dart';
import '../data/home_models.dart';
import '../data/home_providers.dart';

/// The composed Home read (Screen 6): the approvals waiting on a decision,
/// the active threads touched in the last seven days, and the digest hour.
///
/// Each section keeps its own failure so a broken read leaves the others
/// usable (Screen 6 Error state). [offline] is true when the device has no
/// connection and the content comes from the cache.
class HomeData {
  const HomeData({
    required this.approvals,
    required this.threads,
    required this.actions,
    required this.memories,
    required this.digestHour,
    required this.shadow,
    required this.approvalsError,
    required this.threadsError,
    required this.actionsError,
    required this.memoriesError,
    required this.shadowError,
    required this.digestError,
    required this.offline,
    required this.loadedAt,
  });

  static const Object _digestUnset = Object();
  static const Object _shadowUnset = Object();

  final List<ApprovalListItem> approvals;
  final List<ThreadListItem> threads;

  /// The owner's proposed memories, newest first (`GET /v1/shadow-memories`).
  /// The Your shadow card names the one waiting for confirmation.
  final List<ShadowMemory> memories;

  /// The owner's own shadow, when the card could name it.
  final HomeShadow? shadow;

  /// The day's actions the digest summary counts (`GET /v1/actions`).
  final List<ActionEntity> actions;

  /// The saved digest hour, or null when the owner has no digest preference
  /// (the declared "digest is off" answer).
  final int? digestHour;
  final bool approvalsError;
  final bool threadsError;
  final bool actionsError;
  final bool memoriesError;
  final bool shadowError;
  final bool digestError;
  final bool offline;
  final DateTime loadedAt;

  HomeData copyWith({
    List<ApprovalListItem>? approvals,
    List<ThreadListItem>? threads,
    List<ActionEntity>? actions,
    List<ShadowMemory>? memories,
    Object? digestHour = _digestUnset,
    Object? shadow = _shadowUnset,
    bool? approvalsError,
    bool? threadsError,
    bool? actionsError,
    bool? memoriesError,
    bool? shadowError,
    bool? digestError,
    bool? offline,
    DateTime? loadedAt,
  }) {
    return HomeData(
      approvals: approvals ?? this.approvals,
      threads: threads ?? this.threads,
      actions: actions ?? this.actions,
      memories: memories ?? this.memories,
      digestHour: identical(digestHour, _digestUnset)
          ? this.digestHour
          : digestHour as int?,
      shadow: identical(shadow, _shadowUnset)
          ? this.shadow
          : shadow as HomeShadow?,
      approvalsError: approvalsError ?? this.approvalsError,
      threadsError: threadsError ?? this.threadsError,
      actionsError: actionsError ?? this.actionsError,
      memoriesError: memoriesError ?? this.memoriesError,
      shadowError: shadowError ?? this.shadowError,
      digestError: digestError ?? this.digestError,
      offline: offline ?? this.offline,
      loadedAt: loadedAt ?? this.loadedAt,
    );
  }
}

/// The outcome of starting the owner-shadow conversation from Home.
class HomeShadowOpenResult {
  const HomeShadowOpenResult._({this.thread, this.failure});

  factory HomeShadowOpenResult.success(ThreadEntity thread) =>
      HomeShadowOpenResult._(thread: thread);

  factory HomeShadowOpenResult.failure(ApiFailure failure) =>
      HomeShadowOpenResult._(failure: failure);

  final ThreadEntity? thread;
  final ApiFailure? failure;
}

class HomeController extends AsyncNotifier<HomeData> {
  @override
  Future<HomeData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    // Reload when the signed-in owner changes so a second account never sees
    // the previous owner's cached summary.
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<HomeData> _load({required bool online}) async {
    final cache = ref.read(homeCacheProvider);
    final now = ref.read(homeNowProvider);

    if (!online) {
      final threads = await cache.readThreads();
      final approvals = await cache.readApprovals();
      final actions = await cache.readActions();
      final digest = await cache.readDigest();
      final shadow = await cache.readShadow();
      final memories = await cache.readMemories();
      return HomeData(
        approvals: approvals?.items ?? const [],
        threads: threads?.items ?? const [],
        actions: actions?.items ?? const [],
        memories: memories?.items ?? const [],
        digestHour: digest?.digestHour,
        shadow: shadow,
        approvalsError: false,
        threadsError: false,
        actionsError: actions == null,
        memoriesError: false,
        shadowError: false,
        // With no cached digest entry the section has no value to show; the
        // screen renders its offline/error state instead of claiming the
        // digest is off (Screen 6 Offline).
        digestError: digest == null,
        offline: true,
        loadedAt: now,
      );
    }

    final api = ref.read(homeApiProvider);
    final threadsFuture = _loadThreads(api, cache);
    final approvalsFuture = _loadApprovals(api, cache);
    final actionsFuture = _loadActions(api, cache, now);
    final digestFuture = _loadDigest(api, cache);
    final shadowFuture = _loadShadow(api, cache);
    final memoriesFuture = _loadMemories(api, cache);
    final threads = await threadsFuture;
    final approvals = await approvalsFuture;
    final actions = await actionsFuture;
    final digest = await digestFuture;
    final shadow = await shadowFuture;
    final memories = await memoriesFuture;

    return HomeData(
      approvals: approvals.value?.items ?? const [],
      threads: threads.value?.items ?? const [],
      actions: actions.value?.items ?? const [],
      memories: memories.value?.items ?? const [],
      digestHour: digest.value?.digestHour,
      shadow: shadow.value,
      approvalsError: approvals.failed,
      threadsError: threads.failed,
      actionsError: actions.failed,
      memoriesError: memories.failed,
      shadowError: shadow.failed || memories.failed,
      digestError: digest.failed,
      offline: false,
      loadedAt: now,
    );
  }

  Future<_Section<HomeShadow>> _loadShadow(HomeApi api, HomeCache cache) async {
    try {
      final shadow = await api.getShadow();
      await cache.writeShadow(shadow);
      return _Section(value: shadow, failed: false);
    } on ApiException {
      return _Section(value: await cache.readShadow(), failed: true);
    }
  }

  Future<_Section<ShadowMemoryPage>> _loadMemories(
    HomeApi api,
    HomeCache cache,
  ) async {
    try {
      final page = await api.listProposedMemories();
      await cache.writeMemories(page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(value: await cache.readMemories(), failed: true);
    }
  }

  Future<_Section<ThreadPage>> _loadThreads(
    HomeApi api,
    HomeCache cache,
  ) async {
    try {
      final page = await api.listThreads();
      await cache.writeThreads(page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(value: await cache.readThreads(), failed: true);
    }
  }

  Future<_Section<ApprovalPage>> _loadApprovals(
    HomeApi api,
    HomeCache cache,
  ) async {
    try {
      final page = await api.listApprovals();
      await cache.writeApprovals(page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(value: await cache.readApprovals(), failed: true);
    }
  }

  Future<_Section<ActionPage>> _loadActions(
    HomeApi api,
    HomeCache cache,
    DateTime now,
  ) async {
    try {
      final page = await api.listActions(
        from: homeDigestActionWindowStart(now),
        to: now,
      );
      await cache.writeActions(page);
      return _Section(value: page, failed: false);
    } on ApiException {
      return _Section(value: await cache.readActions(), failed: true);
    }
  }

  Future<_Section<HomeDigestPreference>> _loadDigest(
    HomeApi api,
    HomeCache cache,
  ) async {
    try {
      final hour = await api.getDigestHour();
      final preference = HomeDigestPreference(digestHour: hour);
      await cache.writeDigest(preference);
      return _Section(value: preference, failed: false);
    } on ApiException {
      return _Section(value: await cache.readDigest(), failed: true);
    }
  }

  /// Retries only the failed approvals section, leaving healthy content in
  /// place (Screen 6 Error state).
  Future<void> retryApprovals() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(homeCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final cached = await cache.readApprovals();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          approvals: cached?.items ?? current.approvals,
          approvalsError: false,
          offline: true,
        ),
      );
      return;
    }
    final section = await _loadApprovals(ref.read(homeApiProvider), cache);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        approvals: section.value?.items ?? current.approvals,
        approvalsError: section.failed,
        offline: false,
      ),
    );
  }

  /// Retries only the failed active-threads section (Screen 6 Error state).
  Future<void> retryThreads() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(homeCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final cached = await cache.readThreads();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          threads: cached?.items ?? current.threads,
          threadsError: false,
          offline: true,
        ),
      );
      return;
    }
    final section = await _loadThreads(ref.read(homeApiProvider), cache);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        threads: section.value?.items ?? current.threads,
        threadsError: section.failed,
        offline: false,
      ),
    );
  }

  /// Retries only the failed digest summary action read (Screen 6 Error
  /// state), leaving the schedule line and every other section usable.
  Future<void> retryActions() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(homeCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final cached = await cache.readActions();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          actions: cached?.items ?? current.actions,
          actionsError: false,
          offline: true,
        ),
      );
      return;
    }
    final section = await _loadActions(
      ref.read(homeApiProvider),
      cache,
      ref.read(homeNowProvider),
    );
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        actions: section.value?.items ?? current.actions,
        actionsError: section.failed,
        offline: false,
      ),
    );
  }

  /// Retries only the failed digest section, leaving the decision card and
  /// active threads usable (Screen 6 Error state).
  Future<void> retryDigest() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(homeCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final cached = await cache.readDigest();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          digestHour: cached?.digestHour,
          digestError: cached == null,
          offline: true,
        ),
      );
      return;
    }
    final section = await _loadDigest(ref.read(homeApiProvider), cache);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        digestHour: section.value?.digestHour,
        digestError: section.failed,
        offline: false,
      ),
    );
  }

  /// Retries the Your shadow card's reads, leaving the decision card and the
  /// other sections usable (Screen 6 Error state).
  Future<void> retryShadow() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(homeCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final shadow = await cache.readShadow();
      final memories = await cache.readMemories();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          shadow: shadow,
          memories: memories?.items ?? current.memories,
          shadowError: false,
          memoriesError: false,
          offline: true,
        ),
      );
      return;
    }
    final api = ref.read(homeApiProvider);
    final shadow = await _loadShadow(api, cache);
    final memories = await _loadMemories(api, cache);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        shadow: shadow.value,
        memories: memories.value?.items ?? current.memories,
        shadowError: shadow.failed || memories.failed,
        memoriesError: memories.failed,
        offline: false,
      ),
    );
  }

  /// Opens the owner's conversation with their own shadow, creating it on the
  /// first visit (Screen 6 Your shadow card, C-001 `POST /v1/threads`).
  ///
  /// The new thread joins the list immediately so the card flips from Start to
  /// Default without reloading the screen.
  Future<HomeShadowOpenResult> openOwnerShadow() async {
    if (ref.read(isOnlineProvider) == false) {
      return HomeShadowOpenResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final thread = await ref.read(homeApiProvider).createOwnerShadowThread();
      final current = state.value;
      if (current != null) {
        final known = current.threads.any(
          (item) => item.thread.id == thread.id,
        );
        state = AsyncData(
          current.copyWith(
            threads: known
                ? current.threads
                : [
                    ThreadListItem(
                      thread: thread,
                      waitingForOwner: false,
                      pendingDecision: null,
                    ),
                    ...current.threads,
                  ],
            shadowError: false,
          ),
        );
      }
      return HomeShadowOpenResult.success(thread);
    } on ApiException catch (error) {
      return HomeShadowOpenResult.failure(error.failure);
    }
  }
}

class _Section<T> {
  const _Section({required this.value, required this.failed});

  final T? value;
  final bool failed;
}

final homeControllerProvider = AsyncNotifierProvider<HomeController, HomeData>(
  HomeController.new,
);
