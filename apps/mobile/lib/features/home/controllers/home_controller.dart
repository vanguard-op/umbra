import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/home_api.dart';
import '../data/home_cache.dart';
import '../data/home_models.dart';
import '../data/home_providers.dart';

/// The composed Home read (Screen 6): the approvals waiting on a decision and
/// the active threads touched in the last seven days.
///
/// Each section keeps its own failure so a broken read leaves the other one
/// usable (Screen 6 Error state). [offline] is true when the device has no
/// connection and the content comes from the cache.
class HomeData {
  const HomeData({
    required this.approvals,
    required this.threads,
    required this.approvalsError,
    required this.threadsError,
    required this.offline,
    required this.loadedAt,
  });

  final List<ApprovalListItem> approvals;
  final List<ThreadListItem> threads;
  final bool approvalsError;
  final bool threadsError;
  final bool offline;
  final DateTime loadedAt;

  HomeData copyWith({
    List<ApprovalListItem>? approvals,
    List<ThreadListItem>? threads,
    bool? approvalsError,
    bool? threadsError,
    bool? offline,
    DateTime? loadedAt,
  }) {
    return HomeData(
      approvals: approvals ?? this.approvals,
      threads: threads ?? this.threads,
      approvalsError: approvalsError ?? this.approvalsError,
      threadsError: threadsError ?? this.threadsError,
      offline: offline ?? this.offline,
      loadedAt: loadedAt ?? this.loadedAt,
    );
  }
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
      return HomeData(
        approvals: approvals?.items ?? const [],
        threads: threads?.items ?? const [],
        approvalsError: false,
        threadsError: false,
        offline: true,
        loadedAt: now,
      );
    }

    final api = ref.read(homeApiProvider);
    final threadsFuture = _loadThreads(api, cache);
    final approvalsFuture = _loadApprovals(api, cache);
    final threads = await threadsFuture;
    final approvals = await approvalsFuture;

    return HomeData(
      approvals: approvals.value?.items ?? const [],
      threads: threads.value?.items ?? const [],
      approvalsError: approvals.failed,
      threadsError: threads.failed,
      offline: false,
      loadedAt: now,
    );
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
}

class _Section<T> {
  const _Section({required this.value, required this.failed});

  final T? value;
  final bool failed;
}

final homeControllerProvider = AsyncNotifierProvider<HomeController, HomeData>(
  HomeController.new,
);
