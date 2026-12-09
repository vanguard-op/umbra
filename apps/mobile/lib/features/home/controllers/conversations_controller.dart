import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../data/home_api.dart';
import '../data/home_cache.dart';
import '../data/home_models.dart';
import '../data/home_providers.dart';
import '../data/home_selection.dart';
import 'home_controller.dart';

/// The loaded conversation list (Screen 7). [offline] is true when the content
/// is the cached list and the screen shows its stale notice.
class ConversationsData {
  const ConversationsData({
    required this.threads,
    required this.proposals,
    required this.approvals,
    required this.shadow,
    required this.error,
    required this.shadowError,
    required this.offline,
    required this.loadedAt,
  });

  final List<ThreadListItem> threads;

  /// The owner-shadow conversation's proposals and the pending approvals they
  /// surface (C-001 revision 21; Screen 7 Shadow row).
  final List<HomeThreadProposal> proposals;
  final List<ApprovalListItem> approvals;

  /// The owner's own shadow, when the pinned row could name it (Screen 7
  /// Shadow row).
  final HomeShadow? shadow;
  final bool error;

  /// The shadow, proposals, or approvals read failed; the row offers a retry
  /// without hiding the friend list (Screen 7 Shadow row Error).
  final bool shadowError;
  final bool offline;
  final DateTime loadedAt;

  ConversationsData copyWith({
    List<ThreadListItem>? threads,
    List<HomeThreadProposal>? proposals,
    List<ApprovalListItem>? approvals,
    Object? shadow = _shadowUnset,
    bool? error,
    bool? shadowError,
    bool? offline,
    DateTime? loadedAt,
  }) {
    return ConversationsData(
      threads: threads ?? this.threads,
      proposals: proposals ?? this.proposals,
      approvals: approvals ?? this.approvals,
      shadow: identical(shadow, _shadowUnset)
          ? this.shadow
          : shadow as HomeShadow?,
      error: error ?? this.error,
      shadowError: shadowError ?? this.shadowError,
      offline: offline ?? this.offline,
      loadedAt: loadedAt ?? this.loadedAt,
    );
  }
}

const Object _shadowUnset = Object();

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
        proposals: (await cache.readThreadProposals()) ?? const [],
        approvals: (await cache.readApprovals())?.items ?? const [],
        shadow: await cache.readShadow(),
        error: false,
        shadowError: false,
        offline: true,
        loadedAt: now,
      );
    }

    try {
      final api = ref.read(homeApiProvider);
      final page = await api.listThreads();
      await cache.writeThreads(page);
      final shadowRead = await _readSection(api.getShadow, cache.writeShadow);
      var approvals = const <ApprovalListItem>[];
      var approvalsFailed = false;
      try {
        final approvalPage = await api.listApprovals();
        await cache.writeApprovals(approvalPage);
        approvals = approvalPage.items;
      } on ApiException {
        approvals = (await cache.readApprovals())?.items ?? const [];
        approvalsFailed = true;
      }
      final proposalsRead = await _loadProposals(api, cache, page.items);
      return ConversationsData(
        threads: page.items,
        proposals: proposalsRead.value,
        approvals: approvals,
        shadow: shadowRead.value,
        error: false,
        shadowError:
            shadowRead.failed || approvalsFailed || proposalsRead.failed,
        offline: false,
        loadedAt: now,
      );
    } on ApiException {
      final page = await cache.readThreads();
      return ConversationsData(
        threads: page?.items ?? const [],
        proposals: (await cache.readThreadProposals()) ?? const [],
        approvals: (await cache.readApprovals())?.items ?? const [],
        shadow: await cache.readShadow(),
        error: true,
        shadowError: false,
        offline: false,
        loadedAt: now,
      );
    }
  }

  /// Reads the shadow name and caches it; a failed read returns the cached
  /// name so the row stays usable, and the row offers a retry (Screen 7
  /// Shadow row Error).
  Future<_ShadowRead> _readSection(
    Future<HomeShadow> Function() read,
    Future<void> Function(HomeShadow) cache,
  ) async {
    try {
      final value = await read();
      await cache(value);
      return _ShadowRead(value: value);
    } on ApiException {
      return _ShadowRead(
        value: await ref.read(homeCacheProvider).readShadow(),
        failed: true,
      );
    }
  }

  Future<_ProposalRead> _loadProposals(
    HomeApi api,
    HomeCache cache,
    Iterable<ThreadListItem> threads,
  ) async {
    final owner = ownerShadowThread(threads);
    if (owner == null) {
      // No owner-shadow conversation means no proposals to place on the
      // pinned row, whatever an older cache holds.
      return const _ProposalRead(value: <HomeThreadProposal>[]);
    }
    try {
      final proposals = await api.listThreadProposals(owner.thread.id);
      await cache.writeThreadProposals(proposals);
      return _ProposalRead(value: proposals);
    } on ApiException {
      return _ProposalRead(
        value: await cache.readThreadProposals() ?? const [],
        failed: true,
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
    final online = ref.read(isOnlineProvider) != false;
    final next = await _load(online: online);
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      next.copyWith(
        // A failed refresh keeps the rows the screen already shows.
        threads: next.error ? current.threads : next.threads,
        error: next.error,
        offline: next.offline,
      ),
    );
  }

  /// Retries only the shadow row's reads, leaving the friend list usable
  /// (Screen 7 Shadow row Error).
  Future<void> retryShadow() async {
    final current = state.value;
    if (current == null) {
      return;
    }
    final cache = ref.read(homeCacheProvider);
    if (ref.read(isOnlineProvider) == false) {
      state = AsyncData(
        current.copyWith(
          shadow: await cache.readShadow(),
          proposals:
              (await cache.readThreadProposals()) ?? current.proposals,
          approvals: (await cache.readApprovals())?.items ?? current.approvals,
          shadowError: false,
          offline: true,
        ),
      );
      return;
    }
    final api = ref.read(homeApiProvider);
    final shadow = await _readSection(api.getShadow, cache.writeShadow);
    final proposals = await _loadProposals(api, cache, current.threads);
    var approvals = current.approvals;
    var approvalsFailed = false;
    try {
      final page = await api.listApprovals();
      await cache.writeApprovals(page);
      approvals = page.items;
    } on ApiException {
      approvalsFailed = true;
    }
    if (!ref.mounted) {
      return;
    }
    state = AsyncData(
      current.copyWith(
        shadow: shadow.value,
        proposals: proposals.value,
        approvals: approvals,
        shadowError:
            shadow.failed || proposals.failed || approvalsFailed,
        offline: false,
      ),
    );
  }

  /// Opens the owner-shadow conversation, creating it on the first visit
  /// (Screen 7 App bar + and Talk to Aster; Flow 12).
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

class _ShadowRead {
  const _ShadowRead({required this.value, this.failed = false});

  final HomeShadow? value;
  final bool failed;
}

class _ProposalRead {
  const _ProposalRead({required this.value, this.failed = false});

  final List<HomeThreadProposal> value;
  final bool failed;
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
