import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/action_log_controller.dart';
import '../data/activity_models.dart';
import '../data/activity_providers.dart';
import 'activity_format.dart';
import 'widgets/action_log_filter_sheet.dart';
import 'widgets/action_log_filters.dart';
import 'widgets/action_log_skeleton.dart';
import 'widgets/action_row.dart';

/// Screen 15: every action the shadow proposed, executed, failed, or undid.
///
/// The most recent action owns the first view as a lead card; the filters and
/// the remaining rows stay quieter beneath it. Every declared state is composed
/// here: loading, empty, error, offline, no-match, and a long description that
/// truncates without losing its status or time (FEAT-008).
class ActionLogScreen extends ConsumerStatefulWidget {
  const ActionLogScreen({super.key});

  @override
  ConsumerState<ActionLogScreen> createState() => _ActionLogScreenState();
}

class _ActionLogScreenState extends ConsumerState<ActionLogScreen> {
  final _searchController = TextEditingController();
  bool _searching = false;
  String _query = '';

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  void _toggleSearch() {
    setState(() {
      _searching = !_searching;
      if (!_searching) {
        _query = '';
        _searchController.clear();
      }
    });
  }

  /// The three filters the location currently names.
  ///
  /// The location is the single source in the app, so a filtered link, a back
  /// navigation, and a reload apply the same filters. A screen pumped outside a
  /// router (as a widget test may do) falls back to the filter providers.
  ActionFilterSelection _currentFilters() {
    if (GoRouter.maybeOf(context) == null) {
      return ActionFilterSelection(
        status: ref.watch(activityStatusFilterProvider),
        category: ref.watch(activityCategoryFilterProvider),
        dateRange: ref.watch(activityDateRangeFilterProvider),
      );
    }
    return ActionFilterSelection.fromQuery(
      GoRouterState.of(context).uri.queryParameters,
      now: ref.read(activityNowProvider),
    );
  }

  void _applyFilters(ActionFilterSelection filters) {
    final router = GoRouter.maybeOf(context);
    if (router == null) {
      ref.read(activityStatusFilterProvider.notifier).select(filters.status);
      ref
          .read(activityCategoryFilterProvider.notifier)
          .select(filters.category);
      ref
          .read(activityDateRangeFilterProvider.notifier)
          .select(filters.dateRange);
      return;
    }
    _syncLocation(filters);
  }

  /// Writes the selection into the Screen 15 location so the link keeps it.
  ///
  /// The other query parameters survive, and an unfiltered selection removes
  /// every filter key rather than leaving an empty value behind.
  void _syncLocation(ActionFilterSelection filters) {
    final router = GoRouter.maybeOf(context);
    if (router == null) {
      return;
    }
    final current = router.routerDelegate.currentConfiguration.uri;
    final query = <String, String>{...current.queryParameters}
      ..remove('range')
      ..remove('start')
      ..remove('end')
      ..remove('status')
      ..remove('category')
      ..addAll(filters.toQuery());
    final location = Uri(path: current.path, queryParameters: query).toString();
    if (location != current.toString()) {
      router.go(location);
    }
  }

  Future<void> _openFilterSheet(ActionFilterSelection filters) async {
    final next = await ActionLogFilterSheet.show(
      context,
      initial: filters,
      now: ref.read(activityNowProvider),
    );
    if (!mounted || next == null) {
      return;
    }
    _applyFilters(next);
  }

  void _clearFilters() {
    _searchController.clear();
    setState(() {
      _query = '';
      _searching = false;
    });
    _applyFilters(const ActionFilterSelection.all());
  }

  void _openAction(String actionId) {
    GoRouter.maybeOf(context)
        ?.push('/activity/${Uri.encodeComponent(actionId)}');
  }

  void _goHome() {
    GoRouter.maybeOf(context)?.go('/home');
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final filters = _currentFilters();
    final async = ref.watch(actionLogControllerProvider(filters));

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.activityTitle,
        subtitle: l10n.activitySubtitle,
        actions: [
          IconButton(
            tooltip: _searching
                ? l10n.activitySearchClose
                : l10n.activitySearchLabel,
            icon: Icon(_searching ? Icons.close : Icons.search),
            onPressed: _toggleSearch,
          ),
        ],
      ),
      body: async.when(
        loading: () => _frame(context, const ActionLogSkeleton()),
        error: (error, stack) => _frame(
          context,
          UmbraErrorState(
            headline: l10n.activityLoadError,
            body: l10n.onboardingGenericError,
            retryLabel: l10n.retryLabel,
            onRetry: () =>
                ref.read(actionLogControllerProvider(filters).notifier).retry(),
          ),
        ),
        data: (data) => _buildBody(context, data),
      ),
    );
  }

  Widget _buildBody(BuildContext context, ActionLogData data) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final now = ref.watch(activityNowProvider);
    final visible = [
      for (final action in data.actions)
        if (actionMatchesQuery(l10n, action, _query)) action,
    ];
    final filtersActive = data.filters.isActive || _query.trim().isNotEmpty;

    final children = <Widget>[
      if (data.offline) ...[
        UmbraInlineNotice(
          message: l10n.activityOffline,
          tone: UmbraNoticeTone.warning,
          icon: Icons.cloud_off_outlined,
        ),
        SizedBox(height: spacing.space5),
      ],
      if (data.failed) ...[
        UmbraErrorState(
          headline: l10n.activityLoadError,
          body: l10n.onboardingGenericError,
          retryLabel: l10n.retryLabel,
          onRetry: () => ref
              .read(actionLogControllerProvider(data.filters).notifier)
              .retry(),
        ),
        SizedBox(height: spacing.space5),
      ],
      if (_searching) ...[
        UmbraField(
          label: l10n.activitySearchLabel,
          hint: l10n.activitySearchHint,
          controller: _searchController,
          autofocus: true,
          textInputAction: TextInputAction.search,
          onChanged: (value) => setState(() => _query = value),
        ),
        SizedBox(height: spacing.space4),
      ],
      ActionLogFilters(
        filters: data.filters,
        now: now,
        onOpen: () => _openFilterSheet(data.filters),
        onChanged: _applyFilters,
      ),
      SizedBox(height: spacing.space5),
    ];

    if (visible.isEmpty) {
      if (!data.failed) {
        children.add(
          filtersActive
              ? UmbraEmptyState(
                  icon: Icons.search_off,
                  headline: l10n.activityNoMatchHeadline,
                  body: data.dateRange.isActive
                      ? l10n.activityNoMatchRangeBody(
                          actionDateRangePhrase(l10n, data.dateRange, now: now),
                        )
                      : l10n.activityNoMatchBody,
                  actionLabel: l10n.activityNoMatchClear,
                  onAction: _clearFilters,
                  compact: true,
                )
              : UmbraEmptyState(
                  icon: Icons.history,
                  headline: l10n.activityEmptyHeadline,
                  body: l10n.activityEmptyBody,
                  actionLabel: l10n.activityEmptyAction,
                  onAction: _goHome,
                  compact: true,
                ),
        );
      }
    } else {
      children.add(
        ActionLeadCard(
          record: visible.first,
          now: now,
          onOpen: () => _openAction(visible.first.action.id),
        ),
      );
      if (visible.length > 1) {
        children.add(SizedBox(height: spacing.space6));
        children.add(
          Text(
            l10n.activityEarlierHeading,
            style: context.umbraType.heading2.copyWith(
              color: context.umbraColors.textPrimary,
            ),
          ),
        );
        children.add(SizedBox(height: spacing.space2));
        for (var index = 1; index < visible.length; index++) {
          children.add(
            ActionLogRow(
              record: visible[index],
              now: now,
              showDivider: index < visible.length - 1,
              onOpen: () => _openAction(visible[index].action.id),
            ),
          );
        }
      }
      if (data.nextCursor != null && _query.trim().isEmpty) {
        if (data.loadMoreFailed) {
          children.add(SizedBox(height: spacing.space4));
          children.add(
            UmbraInlineNotice(
              message: l10n.activityLoadMoreError,
              tone: UmbraNoticeTone.warning,
              actionLabel: l10n.retryLabel,
              onAction: () => ref
                  .read(actionLogControllerProvider(data.filters).notifier)
                  .loadMore(),
            ),
          );
        }
        children.add(SizedBox(height: spacing.space4));
        children.add(
          UmbraButton(
            label: l10n.activityLoadMore,
            variant: UmbraButtonVariant.secondary,
            loading: data.loadingMore,
            onPressed: () => ref
                .read(actionLogControllerProvider(data.filters).notifier)
                .loadMore(),
          ),
        );
      }
    }

    return RefreshIndicator(
      onRefresh: () =>
          ref.read(actionLogControllerProvider(data.filters).notifier).retry(),
      child: _list(context, children),
    );
  }
}

Widget _frame(BuildContext context, Widget child) {
  final spacing = context.umbraSpace;
  return ListView(
    physics: const AlwaysScrollableScrollPhysics(),
    padding: EdgeInsets.fromLTRB(
      _gutter(context),
      spacing.space4,
      _gutter(context),
      spacing.space6,
    ),
    children: [
      Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: _contentWidth(context)),
          child: child,
        ),
      ),
    ],
  );
}

Widget _list(BuildContext context, List<Widget> children) {
  final spacing = context.umbraSpace;
  return ListView(
    physics: const AlwaysScrollableScrollPhysics(),
    padding: EdgeInsets.fromLTRB(
      _gutter(context),
      spacing.space4,
      _gutter(context),
      spacing.space6,
    ),
    children: [
      Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: _contentWidth(context)),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: children,
          ),
        ),
      ),
    ],
  );
}

double _gutter(BuildContext context) {
  return switch (context.umbra.deviceClass) {
    UmbraDeviceClass.mobile ||
    UmbraDeviceClass.phablet => context.umbraSpace.space4,
    _ => context.umbraSpace.space8,
  };
}

double _contentWidth(BuildContext context) {
  return switch (context.umbra.deviceClass) {
    UmbraDeviceClass.mobile || UmbraDeviceClass.phablet => double.infinity,
    _ => context.umbraSpace.space8 * 12,
  };
}
