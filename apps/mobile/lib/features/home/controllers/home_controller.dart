import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../memory/data/memory_models.dart';
import '../data/digest_models.dart';
import '../data/home_api.dart';
import '../data/home_cache.dart';
import '../data/home_models.dart';
import '../data/home_providers.dart';
import '../data/home_selection.dart';

/// The composed Home read (Screen 6): the approvals waiting on a decision,
/// the active threads touched in the last seven days, and the day's digest.
///
/// Each section keeps its own failure so a broken read leaves the others
/// usable (Screen 6 Error state). [offline] is true when the device has no
/// connection and the content comes from the cache.
class HomeData {
  const HomeData({
    required this.approvals,
    required this.threads,
    required this.memories,
    required this.proposals,
    required this.latestDigest,
    required this.digestPreference,
    required this.shadow,
    required this.approvalsError,
    required this.threadsError,
    required this.memoriesError,
    required this.shadowError,
    required this.digestError,
    required this.offline,
    required this.loadedAt,
  });

  static const Object _digestUnset = Object();
  static const Object _preferenceUnset = Object();
  static const Object _shadowUnset = Object();

  final List<ApprovalListItem> approvals;
  final List<ThreadListItem> threads;

  /// The owner's proposed memories, newest first (`GET /v1/shadow-memories`).
  /// The Your shadow card names the one waiting for confirmation.
  final List<ShadowMemory> memories;

  /// The owner-shadow conversation's thread proposals (C-001 revision 21).
  /// The Your shadow card names the one waiting for confirmation.
  final List<HomeThreadProposal> proposals;

  /// The owner's own shadow, when the card could name it.
  final HomeShadow? shadow;

  /// The newest digest Home's card summarises (`GET /v1/digests`). Null means
  /// no digest has been built for this owner yet (Screen 6 Digest card Empty).
  final DigestView? latestDigest;

  /// The digest hour and quiet window the card paints (C-001
  /// NotificationPreference). Null when the read failed or no preference is
  /// saved.
  final DigestPreference? digestPreference;
  final bool approvalsError;
  final bool threadsError;
  final bool memoriesError;
  final bool shadowError;
  final bool digestError;
  final bool offline;
  final DateTime loadedAt;

  HomeData copyWith({
    List<ApprovalListItem>? approvals,
    List<ThreadListItem>? threads,
    List<ShadowMemory>? memories,
    List<HomeThreadProposal>? proposals,
    Object? latestDigest = _digestUnset,
    Object? digestPreference = _preferenceUnset,
    Object? shadow = _shadowUnset,
    bool? approvalsError,
    bool? threadsError,
    bool? memoriesError,
    bool? shadowError,
    bool? digestError,
    bool? offline,
    DateTime? loadedAt,
  }) {
    return HomeData(
      approvals: approvals ?? this.approvals,
      threads: threads ?? this.threads,
      memories: memories ?? this.memories,
      proposals: proposals ?? this.proposals,
      latestDigest: identical(latestDigest, _digestUnset)
          ? this.latestDigest
          : latestDigest as DigestView?,
      digestPreference: identical(digestPreference, _preferenceUnset)
          ? this.digestPreference
          : digestPreference as DigestPreference?,
      shadow: identical(shadow, _shadowUnset)
          ? this.shadow
          : shadow as HomeShadow?,
      approvalsError: approvalsError ?? this.approvalsError,
      threadsError: threadsError ?? this.threadsError,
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
      final digest = await cache.readLatestDigest();
      final shadow = await cache.readShadow();
      final memories = await cache.readMemories();
      final proposals = await cache.readThreadProposals();
      return HomeData(
        approvals: approvals?.items ?? const [],
        threads: threads?.items ?? const [],
        memories: memories?.items ?? const [],
        proposals: proposals ?? const [],
        latestDigest: digest?.digest,
        digestPreference: digest?.preference,
        shadow: shadow,
        approvalsError: false,
        threadsError: false,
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
    final digestFuture = _loadLatestDigest(api, cache);
    final shadowFuture = _loadShadow(api, cache);
    final memoriesFuture = _loadMemories(api, cache);
    final threads = await threadsFuture;
    final approvals = await approvalsFuture;
    final digest = await digestFuture;
    final shadow = await shadowFuture;
    final memories = await memoriesFuture;
    // Proposals live on the owner-shadow conversation, so the read waits for
    // the thread list to name it (C-001 revision 21).
    final ownerThread = ownerShadowThread(threads.value?.items ?? const []);
    final proposals = ownerThread == null
        ? const _Section<List<HomeThreadProposal>>(
            value: <HomeThreadProposal>[],
            failed: false,
          )
        : await _loadProposals(api, cache, ownerThread.thread.id);

    return HomeData(
      approvals: approvals.value?.items ?? const [],
      threads: threads.value?.items ?? const [],
      memories: memories.value?.items ?? const [],
      proposals: proposals.value ?? const [],
      latestDigest: digest.value?.digest,
      digestPreference: digest.value?.preference,
      shadow: shadow.value,
      approvalsError: approvals.failed,
      threadsError: threads.failed,
      memoriesError: memories.failed,
      shadowError: shadow.failed || memories.failed || proposals.failed,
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

  Future<_Section<List<HomeThreadProposal>>> _loadProposals(
    HomeApi api,
    HomeCache cache,
    String threadId,
  ) async {
    try {
      final proposals = await api.listThreadProposals(threadId);
      await cache.writeThreadProposals(proposals);
      return _Section(value: proposals, failed: false);
    } on ApiException {
      return _Section(value: await cache.readThreadProposals(), failed: true);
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

  /// Reads the newest digest and the owner's digest preference in one section.
  ///
  /// A missing preference is not a failure: the card still renders the digest
  /// it has, with the schedule line only when an hour is saved.
  Future<_Section<LatestDigestSnapshot>> _loadLatestDigest(
    HomeApi api,
    HomeCache cache,
  ) async {
    try {
      final page = await api.listDigests(limit: 1);
      DigestPreference preference;
      try {
        preference = await api.getDigestPreference() ??
            const DigestPreference();
      } on ApiException {
        final cached = await cache.readLatestDigest();
        preference = cached?.preference ?? const DigestPreference();
      }
      final snapshot = LatestDigestSnapshot(
        digest: page.items.isEmpty ? null : page.items.first,
        preference: preference,
      );
      await cache.writeLatestDigest(snapshot);
      return _Section(value: snapshot, failed: false);
    } on ApiException {
      return _Section(value: await cache.readLatestDigest(), failed: true);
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

  /// Retries only the failed digest section, leaving the decision card and
  /// active threads usable (Screen 6 Error state).
  Future<void> retryDigest() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(homeCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final cached = await cache.readLatestDigest();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          latestDigest: cached?.digest,
          digestPreference: cached?.preference,
          digestError: cached == null,
          offline: true,
        ),
      );
      return;
    }
    final section = await _loadLatestDigest(ref.read(homeApiProvider), cache);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        latestDigest: section.value?.digest,
        digestPreference: section.value?.preference,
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
      final proposals = await cache.readThreadProposals();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          shadow: shadow,
          memories: memories?.items ?? current.memories,
          proposals: proposals ?? current.proposals,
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
    final ownerThread = ownerShadowThread(current.threads);
    final proposals = ownerThread == null
        ? _Section<List<HomeThreadProposal>>(
            value: current.proposals,
            failed: false,
          )
        : await _loadProposals(api, cache, ownerThread.thread.id);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        shadow: shadow.value,
        memories: memories.value?.items ?? current.memories,
        proposals: proposals.value ?? current.proposals,
        shadowError: shadow.failed || memories.failed || proposals.failed,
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
