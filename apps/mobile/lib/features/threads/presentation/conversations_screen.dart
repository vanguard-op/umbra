import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../../home/controllers/conversations_controller.dart';
import '../../home/data/home_models.dart';
import '../../home/data/home_providers.dart';
import '../../home/data/home_selection.dart';
import '../../home/presentation/home_layout.dart';
import '../../home/presentation/widgets/conversations_thread_row.dart';

const String _emptyThreadMaster = 'assets/empty-thread/master.svg';
const String _emptyThreadDark = 'assets/empty-thread/dark.svg';

/// Screen 7: every thread the owner can read.
///
/// The row with the clearest next action leads the list; search and filters
/// stay quieter above it. The declared empty illustration is used only when
/// the owner has no thread at all (FEAT-004).
class ConversationsScreen extends ConsumerStatefulWidget {
  const ConversationsScreen({super.key});

  @override
  ConsumerState<ConversationsScreen> createState() =>
      _ConversationsScreenState();
}

class _ConversationsScreenState extends ConsumerState<ConversationsScreen> {
  final TextEditingController _search = TextEditingController();
  final FocusNode _searchFocus = FocusNode();

  @override
  void dispose() {
    _search.dispose();
    _searchFocus.dispose();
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
    // With no thread at all there is nothing to search or filter, so those
    // controls step aside and the declared empty state owns the first view.
    final hasThreads = conversations.asData?.value.threads.isNotEmpty ?? true;

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.conversationsTitle,
        subtitle: l10n.conversationsSubtitle,
        actions: [
          if (hasThreads)
            IconButton(
              tooltip: l10n.conversationsSearchLabel,
              icon: const Icon(Icons.search),
              onPressed: _searchFocus.requestFocus,
            ),
        ],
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
    final visible = filterConversations(
      data.threads,
      tab: filter.tab,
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
                      focusNode: _searchFocus,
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
                    _FilterTabs(
                      selected: filter.tab,
                      onSelected: (tab) => ref
                          .read(conversationsFilterProvider.notifier)
                          .setTab(tab),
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

class _FilterTabs extends StatelessWidget {
  const _FilterTabs({required this.selected, required this.onSelected});

  final ConversationsTab selected;
  final ValueChanged<ConversationsTab> onSelected;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final tabs = <(ConversationsTab, String)>[
      (ConversationsTab.active, l10n.conversationsTabActive),
      (ConversationsTab.waiting, l10n.conversationsTabWaiting),
      (ConversationsTab.closed, l10n.conversationsTabClosed),
    ];

    return Semantics(
      container: true,
      label: l10n.conversationsFiltersLabel,
      child: Wrap(
        spacing: spacing.space2,
        runSpacing: spacing.space2,
        children: [
          for (final (tab, label) in tabs)
            _FilterTab(
              label: label,
              selected: selected == tab,
              onTap: () => onSelected(tab),
            ),
        ],
      ),
    );
  }
}

class _FilterTab extends StatelessWidget {
  const _FilterTab({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Semantics(
      button: true,
      selected: selected,
      label: label,
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(UmbraRadii.full),
          child: Container(
            constraints: BoxConstraints(minHeight: sizing.buttonHeight),
            alignment: Alignment.center,
            padding: EdgeInsets.symmetric(horizontal: spacing.space4),
            decoration: BoxDecoration(
              color: selected ? colors.dusk100 : colors.surface,
              borderRadius: BorderRadius.circular(UmbraRadii.full),
            ),
            child: Text(
              label,
              style: type.label.copyWith(
                color: selected ? colors.dusk700 : colors.textSecondary,
              ),
            ),
          ),
        ),
      ),
    );
  }
}
