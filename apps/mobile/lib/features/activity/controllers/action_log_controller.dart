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
  ActionLogController(this._dateRange);

  /// The range this family instance reads, taken from the Screen 15 location.
  ///
  /// Keeping the range in the family key rather than in mutable controller
  /// state lets a location change build a fresh read with the right bounds; the
  /// status and category live in their own providers so they survive it.
  final ActionDateRange _dateRange;

  @override
  Future<ActionLogData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    final status = ref.watch(activityStatusFilterProvider);
    final category = ref.watch(activityCategoryFilterProvider);
    // Reload when the owner changes so a second account never sees the previous
    // owner's cached activity.
    ref.watch(sessionStateProvider);
    return _load(online: online, status: status, category: category);
  }

  Future<ActionLogData> _load({
    required bool online,
    required ActionStatusFilter status,
    required ActionCategoryFilter category,
  }) async {
    final cache = ref.read(activityCacheProvider);

    if (!online) {
      final cached = await cache.readActions();
      return ActionLogData(
        actions: filterActions(
          cached?.items ?? const [],
          status: status,
          category: category,
          dateRange: _dateRange,
        ),
        status: status,
        category: category,
        dateRange: _dateRange,
        offline: true,
      );
    }

    try {
      final page = await ref
          .read(activityApiProvider)
          .listActions(
            statuses: status.statuses,
            category: category.value,
            from: _dateRange.from,
            to: _dateRange.to,
          );
      // Only the unfiltered page is a safe offline snapshot; a filtered read
      // must not replace it.
      if (status == ActionStatusFilter.all &&
          category == ActionCategoryFilter.all &&
          !_dateRange.isActive) {
        await cache.writeActions(page);
      }
      return ActionLogData(
        actions: page.items,
        status: status,
        category: category,
        dateRange: _dateRange,
        nextCursor: page.nextCursor,
      );
    } on ApiException {
      final cached = await cache.readActions();
      return ActionLogData(
        actions: filterActions(
          cached?.items ?? const [],
          status: status,
          category: category,
          dateRange: _dateRange,
        ),
        status: status,
        category: category,
        dateRange: _dateRange,
        failed: true,
      );
    }
  }

  /// Selects a status tab; its provider change re-runs [build] once.
  void setStatus(ActionStatusFilter status) {
    if (status == ref.read(activityStatusFilterProvider)) {
      return;
    }
    ref.read(activityStatusFilterProvider.notifier).select(status);
  }

  /// Selects a category tab; its provider change re-runs [build] once.
  void setCategory(ActionCategoryFilter category) {
    if (category == ref.read(activityCategoryFilterProvider)) {
      return;
    }
    ref.read(activityCategoryFilterProvider.notifier).select(category);
  }

  /// Clears the status and category tabs for the Screen 15 Clear filters action.
  ///
  /// The screen clears the date range by returning to the unfiltered location,
  /// which builds the All time instance; only the two providers are reset here.
  void resetFilters() {
    ref
        .read(activityStatusFilterProvider.notifier)
        .select(ActionStatusFilter.all);
    ref
        .read(activityCategoryFilterProvider.notifier)
        .select(ActionCategoryFilter.all);
  }

  /// Reloads the current filter after a failed read (Screen 15 retry).
  Future<void> retry() => _reload();

  Future<void> _reload() async {
    final status = ref.read(activityStatusFilterProvider);
    final category = ref.read(activityCategoryFilterProvider);
    state = const AsyncLoading();
    final next = await AsyncValue.guard(
      () => _load(
        online: ref.read(isOnlineProvider) != false,
        status: status,
        category: category,
      ),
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
    .family<ActionLogController, ActionLogData, ActionDateRange>(
      ActionLogController.new,
      // The screen owns its retry control; an automatic provider retry would
      // hide the declared inline error behind a loading skeleton.
      retry: (retryCount, error) => null,
    );
