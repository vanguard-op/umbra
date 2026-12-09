import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../../home/controllers/conversations_controller.dart';
import '../../home/data/home_models.dart';
import '../../home/data/home_providers.dart';
import '../../home/data/home_selection.dart';
import '../../home/presentation/home_layout.dart';
import '../../home/presentation/widgets/conversations_thread_row.dart';
import 'conversation_filters.dart';

const String _emptyThreadMaster = 'assets/empty-thread/master.svg';
const String _emptyThreadDark = 'assets/empty-thread/dark.svg';

/// Screen 7: every thread the owner can read.
///
/// The row with the clearest next action leads the list; one search field and
/// one compact segmented filter stay quieter above it. The declared empty
/// illustration is used only when the owner has no thread at all (FEAT-004).
class ConversationsScreen extends ConsumerStatefulWidget {
  const ConversationsScreen({super.key});

  @override
  ConsumerState<ConversationsScreen> createState() =>
      _ConversationsScreenState();
}

class _ConversationsScreenState extends ConsumerState<ConversationsScreen> {
  final TextEditingController _search = TextEditingController();

  /// Whether the owner has chosen a tab on this visit; until they do, a screen
  /// with waiting conversations opens on Waiting.
  bool _choseTab = false;

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  void _clearSearch() {
    _search.clear();
    ref.read(conversationsFilterProvider.notifier).setQuery('');
  }

  void _clearAll() {
    _search.clear();
    ref.read(conversationsFilterProvider.notifier).clear();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final conversations = ref.watch(conversationsControllerProvider);
    final filter = ref.watch(conversationsFilterProvider);

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.conversationsTitle,
        subtitle: l10n.conversationsSubtitle,
      ),
      body: conversations.when(
        loading: () => _loadingFrame(context),
        error: (error, stack) => _messageFrame(
          context,
          UmbraErrorState(
            headline: l10n.conversationsGenericError,
            body: l10n.onboardingGenericError,
            retryLabel: l10n.retryLabel,
            onRetry: () => ref.invalidate(conversationsControllerProvider),
          ),
        ),
        data: (data) => _body(context, data, filter, l10n),
      ),
    );
  }

  Widget _body(
    BuildContext context,
    ConversationsData data,
    ConversationsFilter filter,
    AppLocalizations l10n,
  ) {
    final spacing = context.umbraSpace;
    final gutter = homeGutter(context);
    final maxWidth = homeContentWidth(context);
    final counts = conversationCounts(data.threads);
    // Screen 7's Visual Focus is the waiting row, so a screen that opens with
    // something waiting opens on Waiting instead of an empty Active tab. Once
    // the owner picks a tab, their choice holds.
    final tab = _choseTab || counts.waiting == 0
        ? filter.tab
        : ConversationsTab.waiting;
    final visible = filterConversationsBySection(
      data.threads,
      tab: tab,
      query: filter.query,
    );
    final hasThreads = data.threads.isNotEmpty;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: EdgeInsets.fromLTRB(
            gutter,
            spacing.space4,
            gutter,
            spacing.space2,
          ),
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: maxWidth),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (data.offline) ...[
                    UmbraInlineNotice(
                      message: l10n.offlineNotice,
                      tone: UmbraNoticeTone.warning,
                      icon: Icons.cloud_off_outlined,
                    ),
                    SizedBox(height: spacing.space3),
                  ],
                  if (hasThreads) ...[
                    UmbraField(
                      controller: _search,
                      label: l10n.conversationsSearchLabel,
                      hint: l10n.conversationsSearchPlaceholder,
                      textInputAction: TextInputAction.search,
                      onChanged: (value) => ref
                          .read(conversationsFilterProvider.notifier)
                          .setQuery(value),
                      suffixIcon: filter.query.isEmpty
                          ? null
                          : IconButton(
                              tooltip: l10n.conversationsClearSearch,
                              icon: const Icon(Icons.close),
                              onPressed: _clearSearch,
                            ),
                    ),
                    SizedBox(height: spacing.space3),
                    ConversationFilterBar(
                      selected: tab,
                      counts: counts,
                      onSelected: (selected) {
                        _choseTab = true;
                        ref
                            .read(conversationsFilterProvider.notifier)
                            .setTab(selected);
                      },
                    ),
                  ],
                  if (data.error) ...[
                    SizedBox(height: spacing.space3),
                    UmbraErrorState(
                      headline: l10n.conversationsError,
                      body: l10n.onboardingGenericError,
                      retryLabel: l10n.retryLabel,
                      onRetry: () => ref
                          .read(conversationsControllerProvider.notifier)
                          .retry(),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
        Expanded(
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: maxWidth),
              child: !hasThreads
                  ? _empty(context, l10n)
                  : visible.isEmpty
                  ? _noMatch(context, l10n)
                  : _rows(context, visible, l10n, gutter),
            ),
          ),
        ),
      ],
    );
  }

  Widget _rows(
    BuildContext context,
    List<ThreadListItem> visible,
    AppLocalizations l10n,
    double gutter,
  ) {
    final spacing = context.umbraSpace;
    final now = ref.watch(homeNowProvider);
    final currentUserId = ref.watch(sessionStateProvider).value?.user?.id ?? '';
    return ListView.separated(
      padding: EdgeInsets.fromLTRB(
        gutter,
        spacing.space2,
        gutter,
        spacing.space6,
      ),
      itemCount: visible.length,
      separatorBuilder: (context, index) => SizedBox(height: spacing.space1),
      itemBuilder: (context, index) {
        final item = visible[index];
        return ConversationsThreadRow(
          item: item,
          now: now,
          currentUserId: currentUserId,
          focused: index == 0,
          onOpen: () =>
              GoRouter.maybeOf(context)?.push('/threads/${item.thread.id}'),
        );
      },
    );
  }

  Widget _empty(BuildContext context, AppLocalizations l10n) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    final spacing = context.umbraSpace;
    return SingleChildScrollView(
      padding: EdgeInsets.symmetric(vertical: spacing.space5),
      child: UmbraEmptyState(
        icon: Icons.forum_outlined,
        headline: l10n.conversationsEmptyHeadline,
        body: l10n.conversationsEmptyBody,
        actionLabel: l10n.conversationsEmptyAction,
        onAction: () => GoRouter.maybeOf(context)?.go('/friends'),
        illustration: Semantics(
          image: true,
          label: l10n.conversationsEmptyIllustrationAlt,
          child: SvgPicture.asset(
            dark ? _emptyThreadDark : _emptyThreadMaster,
            width: spacing.space8 * 4,
            height: spacing.space8 * 3,
            fit: BoxFit.contain,
            excludeFromSemantics: true,
          ),
        ),
      ),
    );
  }

  Widget _noMatch(BuildContext context, AppLocalizations l10n) {
    return SingleChildScrollView(
      padding: EdgeInsets.symmetric(vertical: context.umbraSpace.space5),
      child: UmbraEmptyState(
        icon: Icons.search_off_outlined,
        headline: l10n.conversationsNoMatchTitle,
        body: l10n.conversationsNoMatchBody,
        actionLabel: l10n.conversationsNoMatchAction,
        onAction: _clearAll,
      ),
    );
  }

  Widget _loadingFrame(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final gutter = homeGutter(context);
    return ListView(
      padding: EdgeInsets.fromLTRB(
        gutter,
        spacing.space4,
        gutter,
        spacing.space6,
      ),
      children: [
        Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: homeContentWidth(context)),
            child: UmbraLoadingState(label: l10n.conversationsLoading, rows: 5),
          ),
        ),
      ],
    );
  }

  Widget _messageFrame(BuildContext context, Widget child) {
    final spacing = context.umbraSpace;
    final gutter = homeGutter(context);
    return ListView(
      padding: EdgeInsets.fromLTRB(
        gutter,
        spacing.space4,
        gutter,
        spacing.space6,
      ),
      children: [
        Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: homeContentWidth(context)),
            child: child,
          ),
        ),
      ],
    );
  }
}

/// Screen 7's one-row segmented filter (Screen 7 Filter tabs).
///
/// The count lives in the segment and the selected state explains itself in a
/// single supporting line, so the control stays compact at 393 width and the
/// meaning of each state is never carried by colour alone.
class ConversationFilterBar extends StatelessWidget {
  const ConversationFilterBar({
    super.key,
    required this.selected,
    required this.counts,
    required this.onSelected,
  });

  final ConversationsTab selected;
  final ConversationCounts counts;
  final ValueChanged<ConversationsTab> onSelected;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final tabs = <(ConversationsTab, String)>[
      (ConversationsTab.active, l10n.conversationsTabActive),
      (ConversationsTab.waiting, l10n.conversationsTabWaiting),
      (ConversationsTab.closed, l10n.conversationsTabClosed),
    ];
    final description = switch (selected) {
      ConversationsTab.active => l10n.conversationsStateActive,
      ConversationsTab.waiting => l10n.conversationsStateWaiting,
      ConversationsTab.closed => l10n.conversationsStateClosed,
    };

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Semantics(
          container: true,
          label: l10n.conversationsFiltersLabel,
          child: DecoratedBox(
            decoration: BoxDecoration(
              color: colors.surfaceSecondary,
              borderRadius: BorderRadius.circular(UmbraRadii.full),
            ),
            child: Row(
              children: [
                for (final (tab, label) in tabs)
                  Expanded(
                    child: _FilterSegment(
                      label: label,
                      count: counts.countFor(tab),
                      selected: selected == tab,
                      onTap: () => onSelected(tab),
                    ),
                  ),
              ],
            ),
          ),
        ),
        SizedBox(height: spacing.space2),
        Text(
          description,
          style: type.caption.copyWith(color: colors.textSecondary),
        ),
      ],
    );
  }
}

class _FilterSegment extends StatelessWidget {
  const _FilterSegment({
    required this.label,
    required this.count,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final int count;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Semantics(
      button: true,
      selected: selected,
      label: l10n.conversationsFilterSemantics(label, count),
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(UmbraRadii.full),
            child: AnimatedContainer(
              duration: UmbraMotion.resolve(context, UmbraMotion.fast),
              curve: UmbraMotion.curveFor(context),
              constraints: BoxConstraints(minHeight: sizing.buttonHeight),
              alignment: Alignment.center,
              padding: EdgeInsets.symmetric(horizontal: spacing.space2),
              decoration: selected
                  ? BoxDecoration(
                      color: colors.dusk100,
                      borderRadius: BorderRadius.circular(UmbraRadii.full),
                    )
                  : null,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Flexible(
                    child: Text(
                      label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.label.copyWith(
                        color: selected ? colors.dusk700 : colors.textSecondary,
                      ),
                    ),
                  ),
                  SizedBox(width: spacing.space1),
                  Text(
                    '$count',
                    maxLines: 1,
                    style: type.caption.copyWith(
                      color: selected ? colors.dusk700 : colors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
