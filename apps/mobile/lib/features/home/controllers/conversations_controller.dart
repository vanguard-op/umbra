import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/home_models.dart';
import '../data/home_providers.dart';
import '../data/home_selection.dart';

/// The loaded conversation list (Screen 7). [offline] is true when the content
/// is the cached list and the screen shows its stale notice.
class ConversationsData {
  const ConversationsData({
    required this.threads,
    required this.error,
    required this.offline,
    required this.loadedAt,
  });

  final List<ThreadListItem> threads;
  final bool error;
  final bool offline;
  final DateTime loadedAt;

  ConversationsData copyWith({
    List<ThreadListItem>? threads,
    bool? error,
    bool? offline,
    DateTime? loadedAt,
  }) {
    return ConversationsData(
      threads: threads ?? this.threads,
      error: error ?? this.error,
      offline: offline ?? this.offline,
      loadedAt: loadedAt ?? this.loadedAt,
    );
  }
}

class ConversationsController extends AsyncNotifier<ConversationsData> {
  @override
  Future<ConversationsData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    ref.watch(sessionStateProvider);
    return _load(online: online);
  }

  Future<ConversationsData> _load({required bool online}) async {
    final cache = ref.read(homeCacheProvider);
    final now = ref.read(homeNowProvider);

    if (!online) {
      final page = await cache.readThreads();
      return ConversationsData(
        threads: page?.items ?? const [],
        error: false,
        offline: true,
        loadedAt: now,
      );
    }

    try {
      final page = await ref.read(homeApiProvider).listThreads();
      await cache.writeThreads(page);
      return ConversationsData(
        threads: page.items,
        error: false,
        offline: false,
        loadedAt: now,
      );
    } on ApiException {
      final page = await cache.readThreads();
      return ConversationsData(
        threads: page?.items ?? const [],
        error: true,
        offline: false,
        loadedAt: now,
      );
    }
  }

  /// Retries the failed list read while the search and filters stay usable
  /// (Screen 7 Error state).
  Future<void> retry() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(homeCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      final page = await cache.readThreads();
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(
          threads: page?.items ?? current.threads,
          error: false,
          offline: true,
        ),
      );
      return;
    }
    try {
      final page = await ref.read(homeApiProvider).listThreads();
      await cache.writeThreads(page);
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(
        current.copyWith(threads: page.items, error: false, offline: false),
      );
    } on ApiException {
      if (!ref.mounted) {
        return;
      }
      state = AsyncData(current.copyWith(error: true, offline: false));
    }
  }
}

final conversationsControllerProvider =
    AsyncNotifierProvider<ConversationsController, ConversationsData>(
      ConversationsController.new,
    );

/// The screen-local search text and filter tab. Keeping them out of the read
/// controller means a filter never refetches, and the offline copy stays put.
class ConversationsFilter {
  const ConversationsFilter({
    this.query = '',
    this.tab = ConversationsTab.active,
  });

  final String query;
  final ConversationsTab tab;

  ConversationsFilter copyWith({String? query, ConversationsTab? tab}) {
    return ConversationsFilter(
      query: query ?? this.query,
      tab: tab ?? this.tab,
    );
  }
}

class ConversationsFilterController extends Notifier<ConversationsFilter> {
  @override
  ConversationsFilter build() => const ConversationsFilter();

  void setQuery(String value) {
    state = state.copyWith(query: value.trim());
  }

  void setTab(ConversationsTab tab) {
    state = state.copyWith(tab: tab);
  }

  void clear() {
    state = const ConversationsFilter();
  }
}

final conversationsFilterProvider =
    NotifierProvider<ConversationsFilterController, ConversationsFilter>(
      ConversationsFilterController.new,
    );
