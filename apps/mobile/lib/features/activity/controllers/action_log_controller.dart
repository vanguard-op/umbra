import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../home/data/home_models.dart';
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
    this.nextCursor,
    this.failed = false,
    this.offline = false,
    this.loadingMore = false,
    this.loadMoreFailed = false,
  });

  final List<ActionEntity> actions;
  final ActionStatusFilter status;
  final ActionCategoryFilter category;
  final String? nextCursor;
  final bool failed;
  final bool offline;
  final bool loadingMore;
  final bool loadMoreFailed;

  ActionLogData copyWith({
    List<ActionEntity>? actions,
    ActionStatusFilter? status,
    ActionCategoryFilter? category,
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
      nextCursor: clearNextCursor ? null : (nextCursor ?? this.nextCursor),
      failed: failed ?? this.failed,
      offline: offline ?? this.offline,
      loadingMore: loadingMore ?? this.loadingMore,
      loadMoreFailed: loadMoreFailed ?? this.loadMoreFailed,
    );
  }
}

class ActionLogController extends AsyncNotifier<ActionLogData> {
  ActionStatusFilter _status = ActionStatusFilter.all;
  ActionCategoryFilter _category = ActionCategoryFilter.all;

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

    if (!online) {
      final cached = await cache.readActions();
      return ActionLogData(
        actions: filterActions(
          cached?.items ?? const [],
          status: _status,
          category: _category,
        ),
        status: _status,
        category: _category,
        offline: true,
      );
    }

    try {
      final page = await ref
          .read(activityApiProvider)
          .listActions(
            statuses: _status.statuses,
            category: _category.value,
          );
      // Only the unfiltered page is a safe offline snapshot; a filtered read
      // must not replace it.
      if (_status == ActionStatusFilter.all &&
          _category == ActionCategoryFilter.all) {
        await cache.writeActions(page);
      }
      return ActionLogData(
        actions: page.items,
        status: _status,
        category: _category,
        nextCursor: page.nextCursor,
      );
    } on ApiException {
      final cached = await cache.readActions();
      return ActionLogData(
        actions: filterActions(
          cached?.items ?? const [],
          status: _status,
          category: _category,
        ),
        status: _status,
        category: _category,
        failed: true,
      );
    }
  }

  Future<void> setStatus(ActionStatusFilter status) async {
    if (status == _status) {
      return;
    }
    _status = status;
    await _reload();
  }

  Future<void> setCategory(ActionCategoryFilter category) async {
    if (category == _category) {
      return;
    }
    _category = category;
    await _reload();
  }

  Future<void> resetFilters() async {
    _status = ActionStatusFilter.all;
    _category = ActionCategoryFilter.all;
    await _reload();
  }

  /// Reloads the current filter after a failed read (Screen 15 retry).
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
            statuses: _status.statuses,
            category: _category.value,
            cursor: cursor,
          );
      if (!ref.mounted) {
        return;
      }
      final seen = {for (final action in current.actions) action.id};
      final appended = [
        ...current.actions,
        for (final action in page.items)
          if (!seen.contains(action.id)) action,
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

final actionLogControllerProvider =
    AsyncNotifierProvider<ActionLogController, ActionLogData>(
      ActionLogController.new,
      // The screen owns its retry control; an automatic provider retry would
      // hide the declared inline error behind a loading skeleton.
      retry: (retryCount, error) => null,
    );
