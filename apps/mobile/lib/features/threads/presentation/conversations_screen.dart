import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../../home/controllers/conversations_controller.dart';
import '../../home/data/home_providers.dart';
import '../../home/data/home_selection.dart';
import '../../home/presentation/widgets/thread_row.dart';

/// Screen 7: Conversations.
///
/// The row with the clearest next action owns the first view, so a waiting
/// thread sorts above the rest and carries the tinted step. Search and the
/// filter tabs read the loaded page locally, so they never cost a request and
/// the offline copy stays usable.
class ConversationsScreen extends ConsumerStatefulWidget {
  const ConversationsScreen({super.key});

  @override
  ConsumerState<ConversationsScreen> createState() =>
      _ConversationsScreenState();
}

class _ConversationsScreenState extends ConsumerState<ConversationsScreen> {
  late final TextEditingController _search;

  @override
  void initState() {
    super.initState();
    // Read the filter before the first build so dispose never has to touch
    // `ref`; a lazy field initializer would run during unmount.
    _search = TextEditingController(
      text: ref.read(conversationsFilterProvider).query,
    );
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final data = ref.watch(conversationsControllerProvider);
    final filter = ref.watch(conversationsFilterProvider);
    final now = ref.watch(homeNowProvider);

    final width = MediaQuery.sizeOf(context).width;
    final deviceClass = umbraDeviceClassForWidth(width);
    final maxWidth = switch (deviceClass) {
      UmbraDeviceClass.mobile => double.infinity,
      UmbraDeviceClass.tablet => context.umbraSpace.space8 * 12,
      UmbraDeviceClass.desktop => context.umbraSpace.space8 * 14,
    };
    final horizontal = deviceClass == UmbraDeviceClass.mobile
        ? context.umbraSpace.space5
        : context.umbraSpace.space6;

    return SafeArea(
      bottom: false,
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: maxWidth),
          child: data.when(
            skipLoadingOnRefresh: true,
            loading: () => _ConversationsSkeleton(horizontal: horizontal),
            error: (error, stack) => _ConversationsFailure(
              horizontal: horizontal,
              onRetry: () => ref.invalidate(conversationsControllerProvider),
            ),
            data: (value) => _ConversationsContent(
              data: value,
              filter: filter,
              now: now,
              horizontal: horizontal,
              search: _search,
            ),
          ),
        ),
      ),
    );
  }
}

class _ConversationsContent extends ConsumerWidget {
  const _ConversationsContent({
    required this.data,
    required this.filter,
    required this.now,
    required this.horizontal,
    required this.search,
  });

  final ConversationsData data;
  final ConversationsFilter filter;
  final DateTime now;
  final double horizontal;
  final TextEditingController search;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    final gap = space.space4;
    final rows = filterConversations(
      data.threads,
      tab: filter.tab,
      query: filter.query,
    );
    final filtered =
        filter.query.isNotEmpty || filter.tab != ConversationsTab.active;

    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        Semantics(
          header: true,
          child: Text(
            l10n.conversationsTitle,
            style: tokens.typography.display2.copyWith(
              color: tokens.colors.textPrimary,
            ),
          ),
        ),
        SizedBox(height: space.space2),
        Text(
          l10n.conversationsSubtitle,
          style: tokens.typography.body.copyWith(
            color: tokens.colors.textSecondary,
          ),
        ),
        SizedBox(height: space.space5),
        if (data.offline) ...[
          UmbraOfflineNotice(message: l10n.offlineNotice),
          SizedBox(height: space.space4),
        ],
        _SearchField(search: search),
        SizedBox(height: space.space3),
        _FilterTabs(selected: filter.tab),
        SizedBox(height: space.space4),
        if (data.error)
          Padding(
            padding: EdgeInsets.only(bottom: gap),
            child: UmbraInlineError(
              message: l10n.conversationsError,
              retryLabel: l10n.retryLabel,
              onRetry: () =>
                  ref.read(conversationsControllerProvider.notifier).retry(),
            ),
          ),
        if (!data.error && rows.isEmpty)
          filtered
              ? _NoMatch(
                  onClear: () {
                    search.clear();
                    ref.read(conversationsFilterProvider.notifier).clear();
                  },
                )
              : const _EmptyThreads()
        else
          for (final item in rows) ...[
            ThreadRow(item: item, now: now),
            SizedBox(height: space.space3),
          ],
      ],
    );
  }
}

class _SearchField extends ConsumerWidget {
  const _SearchField({required this.search});

  final TextEditingController search;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    return TextField(
      controller: search,
      textInputAction: TextInputAction.search,
      onSubmitted: (value) =>
          ref.read(conversationsFilterProvider.notifier).setQuery(value),
      decoration: InputDecoration(
        labelText: l10n.conversationsSearchLabel,
        hintText: l10n.conversationsSearchPlaceholder,
        prefixIcon: const Icon(Icons.search),
        suffixIcon: ValueListenableBuilder<TextEditingValue>(
          valueListenable: search,
          builder: (context, value, child) {
            if (value.text.isEmpty) {
              return const SizedBox.shrink();
            }
            return IconButton(
              tooltip: l10n.conversationsClearSearch,
              onPressed: () {
                search.clear();
                ref.read(conversationsFilterProvider.notifier).setQuery('');
              },
              icon: const Icon(Icons.close),
            );
          },
        ),
      ),
    );
  }
}

class _FilterTabs extends ConsumerWidget {
  const _FilterTabs({required this.selected});

  final ConversationsTab selected;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;

    return Semantics(
      container: true,
      explicitChildNodes: true,
      label: l10n.conversationsFiltersLabel,
      child: Wrap(
        spacing: space.space2,
        runSpacing: space.space2,
        children: [
          for (final tab in ConversationsTab.values)
            ChoiceChip(
              label: Text(_label(l10n, tab)),
              selected: tab == selected,
              selectedColor: colors.dusk100,
              backgroundColor: colors.surfaceSecondary,
              side: BorderSide(
                color: tab == selected ? colors.dusk300 : colors.border,
              ),
              labelStyle: tokens.typography.label.copyWith(
                color: tab == selected ? colors.dusk900 : colors.textSecondary,
              ),
              onSelected: (value) {
                if (value) {
                  ref.read(conversationsFilterProvider.notifier).setTab(tab);
                }
              },
            ),
        ],
      ),
    );
  }

  String _label(AppLocalizations l10n, ConversationsTab tab) {
    return switch (tab) {
      ConversationsTab.active => l10n.conversationsTabActive,
      ConversationsTab.waiting => l10n.conversationsTabWaiting,
      ConversationsTab.closed => l10n.conversationsTabClosed,
    };
  }
}

class _EmptyThreads extends StatelessWidget {
  const _EmptyThreads();

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final vertical = space.space6;

    return Padding(
      padding: EdgeInsets.symmetric(vertical: vertical),
      child: Column(
        children: [
          ConstrainedBox(
            constraints: BoxConstraints(maxWidth: space.space8 * 5),
            child: AspectRatio(
              aspectRatio: 4 / 3,
              child: Image.asset(
                'assets/empty-thread/master.png',
                fit: BoxFit.contain,
                semanticLabel: l10n.conversationsEmptyIllustrationAlt,
              ),
            ),
          ),
          SizedBox(height: space.space5),
          Semantics(
            header: true,
            child: Text(
              l10n.conversationsEmptyHeadline,
              textAlign: TextAlign.center,
              style: tokens.typography.heading2.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: space.space2),
          Text(
            l10n.conversationsEmptyBody,
            textAlign: TextAlign.center,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: space.space5),
          FilledButton(
            onPressed: () => context.go(AppRoute.friends.path),
            child: Text(l10n.conversationsEmptyAction),
          ),
        ],
      ),
    );
  }
}

class _NoMatch extends StatelessWidget {
  const _NoMatch({required this.onClear});

  final VoidCallback onClear;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space5;

    return Container(
      padding: EdgeInsets.all(inset),
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Semantics(
            header: true,
            child: Text(
              l10n.conversationsNoMatchTitle,
              style: tokens.typography.heading2.copyWith(
                color: colors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: space.space1),
          Text(
            l10n.conversationsNoMatchBody,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: space.space3),
          TextButton(
            onPressed: onClear,
            child: Text(l10n.conversationsNoMatchAction),
          ),
        ],
      ),
    );
  }
}

class _ConversationsSkeleton extends StatelessWidget {
  const _ConversationsSkeleton({required this.horizontal});

  final double horizontal;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;

    return Semantics(
      label: l10n.conversationsLoading,
      child: ListView(
        padding: EdgeInsets.fromLTRB(
          horizontal,
          space.space5,
          horizontal,
          space.space8,
        ),
        children: [
          UmbraSkeletonBox(height: space.space6, width: space.space8 * 4),
          SizedBox(height: space.space2),
          UmbraSkeletonBox(height: space.space3, width: space.space8 * 3),
          SizedBox(height: space.space5),
          UmbraSkeletonBox(height: tokens.sizing.inputHeight),
          SizedBox(height: space.space4),
          UmbraListSkeleton(label: l10n.conversationsLoading, rows: 5),
        ],
      ),
    );
  }
}

class _ConversationsFailure extends StatelessWidget {
  const _ConversationsFailure({
    required this.horizontal,
    required this.onRetry,
  });

  final double horizontal;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final space = context.umbraSpace;
    return ListView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      children: [
        UmbraEmptyState(
          icon: Icons.cloud_off_outlined,
          headline: l10n.conversationsGenericError,
          actionLabel: l10n.retryLabel,
          onAction: onRetry,
        ),
      ],
    );
  }
}
