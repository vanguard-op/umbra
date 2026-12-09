import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/activity_models.dart';
import '../data/activity_providers.dart';

/// The composed Screen 15 read (FEAT-008).
///
/// [failed] is true when the request failed and a cached page is on screen, so
/// the screen keeps its inline retry while the rows stay visible. [offline] is
/// true when the content comes from the cache.
class ActionLogData {
  const ActionLogData({
    required this.actions,
    required this.status,
    required this.category,
    required this.dateRange,
    this.nextCursor,
    this.failed = false,
    this.offline = false,
    this.loadingMore = false,
    this.loadMoreFailed = false,
  });

  final List<ActivityAction> actions;
  final ActionStatusFilter status;
  final ActionCategoryFilter category;
  final ActionDateRange dateRange;
  final String? nextCursor;
  final bool failed;
  final bool offline;
  final bool loadingMore;
  final bool loadMoreFailed;

  /// The three filters this read carries; the screen uses it to address the
  /// same family instance for retry, load more, and its filter actions.
  ActionFilterSelection get filters => ActionFilterSelection(
    status: status,
    category: category,
    dateRange: dateRange,
  );

  ActionLogData copyWith({
    List<ActivityAction>? actions,
    ActionStatusFilter? status,
    ActionCategoryFilter? category,
    ActionDateRange? dateRange,
    String? nextCursor,
    bool clearNextCursor = false,
    bool? failed,
    bool? offline,
    bool? loadingMore,
    bool? loadMoreFailed,
  }) {
    return ActionLogData(
      actions: actions ?? this.actions,
      status: status ?? this.status,
      category: category ?? this.category,
      dateRange: dateRange ?? this.dateRange,
      nextCursor: clearNextCursor ? null : (nextCursor ?? this.nextCursor),
      failed: failed ?? this.failed,
      offline: offline ?? this.offline,
      loadingMore: loadingMore ?? this.loadingMore,
      loadMoreFailed: loadMoreFailed ?? this.loadMoreFailed,
    );
  }
}

class ActionLogController extends AsyncNotifier<ActionLogData> {
  ActionLogController(this._filters);

  /// The three filters this family instance reads.
  ///
  /// Keeping the selection in the family key rather than in mutable controller
  /// state lets a location change build a fresh read with the right status,
  /// category, and bounds, and lets back navigation restore the same one.
  final ActionFilterSelection _filters;

  @override
  Future<ActionLogData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    // Reload when the owner changes so a second account never sees the previous
    // owner's cached activity.
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<ActionLogData> _load({required bool online}) async {
    final cache = ref.read(activityCacheProvider);
    final filters = _filters;

    if (!online) {
      final cached = await cache.readActions();
      return ActionLogData(
        actions: filterActions(
          cached?.items ?? const [],
          status: filters.status,
          category: filters.category,
          dateRange: filters.dateRange,
        ),
        status: filters.status,
        category: filters.category,
        dateRange: filters.dateRange,
        offline: true,
      );
    }

    try {
      final page = await ref
          .read(activityApiProvider)
          .listActions(
            statuses: filters.status.statuses,
            category: filters.category.value,
            from: filters.dateRange.from,
            to: filters.dateRange.to,
          );
      // Only the unfiltered page is a safe offline snapshot; a filtered read
      // must not replace it.
      if (!filters.isActive) {
        await cache.writeActions(page);
      }
      return ActionLogData(
        actions: page.items,
        status: filters.status,
        category: filters.category,
        dateRange: filters.dateRange,
        nextCursor: page.nextCursor,
      );
    } on ApiException {
      final cached = await cache.readActions();
      return ActionLogData(
        actions: filterActions(
          cached?.items ?? const [],
          status: filters.status,
          category: filters.category,
          dateRange: filters.dateRange,
        ),
        status: filters.status,
        category: filters.category,
        dateRange: filters.dateRange,
        failed: true,
      );
    }
  }

  /// Reloads the current filters after a failed read (Screen 15 retry).
  Future<void> retry() => _reload();

  Future<void> _reload() async {
    state = const AsyncLoading();
    final next = await AsyncValue.guard(
      () => _load(online: ref.read(isOnlineProvider) != false),
    );
    if (!ref.mounted) {
      return;
    }
    state = next;
  }

  /// Appends the next page without losing the rows already on screen.
  Future<void> loadMore() async {
    final current = state.value;
    final cursor = current?.nextCursor;
    if (current == null ||
        cursor == null ||
        current.loadingMore ||
        current.offline) {
      return;
    }
    state = AsyncData(current.copyWith(loadingMore: true));
    try {
      final page = await ref
          .read(activityApiProvider)
          .listActions(
            statuses: current.status.statuses,
            category: current.category.value,
            from: current.dateRange.from,
            to: current.dateRange.to,
            cursor: cursor,
          );
      if (!ref.mounted) {
        return;
      }
      final seen = {for (final action in current.actions) action.action.id};
      final appended = [
        ...current.actions,
        for (final action in page.items)
          if (!seen.contains(action.action.id)) action,
      ];
      state = AsyncData(
        current.copyWith(
          actions: newestFirst(appended),
          nextCursor: page.nextCursor,
          clearNextCursor: page.nextCursor == null,
          loadingMore: false,
          loadMoreFailed: false,
        ),
      );
    } on ApiException {
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(loadingMore: false, loadMoreFailed: true),
      );
    }
  }
}

final actionLogControllerProvider = AsyncNotifierProvider.autoDispose
    .family<ActionLogController, ActionLogData, ActionFilterSelection>(
      ActionLogController.new,
      // The screen owns its retry control; an automatic provider retry would
      // hide the declared inline error behind a loading skeleton.
      retry: (retryCount, error) => null,
    );
