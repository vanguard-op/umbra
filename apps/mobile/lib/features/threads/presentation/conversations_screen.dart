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
import '../../home/data/home_providers.dart';
import '../../home/data/home_selection.dart';
import '../../home/presentation/home_layout.dart';
import '../../home/presentation/widgets/conversations_shadow_row.dart';
import '../../home/presentation/widgets/conversations_thread_row.dart';
import 'conversation_filters.dart';
import 'widgets/sessions_sheet.dart';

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

  /// The + action and the empty-state action open or create the owner-shadow
  /// conversation, then focus its intent composer (Screen 7 App bar +).
  bool _openingShadow = false;
  bool _shadowFailed = false;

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

  /// Opens the most recent session with the owner's shadow at its intent
  /// composer, creating one on the first visit (Screen 7 pinned row and empty
  /// state; Flow 12).
  Future<void> _openShadow(ConversationsData data) async {
    final owner = ownerShadowThread(data.threads);
    if (owner != null) {
      _openSession(owner.thread.id);
      return;
    }
    await _createSession();
  }

  /// Opens the Sessions sheet from the + action: New session pinned first,
  /// then the owner's sessions newest first (Screen 7 Sessions bottom sheet;
  /// FEAT-004).
  Future<void> _openSessions(ConversationsData data) async {
    final l10n = AppLocalizations.of(context);
    final name = data.shadow?.name.trim() ?? '';
    final result = await SessionsSheet.show(
      context,
      shadowName: name.isEmpty ? l10n.threadYourShadow : name,
      sessions: ownerShadowSessions(data.threads),
      now: ref.read(homeNowProvider),
    );
    if (!mounted || result == null) {
      return;
    }
    final sessionId = result.threadId;
    if (sessionId != null) {
      _openSession(sessionId);
      return;
    }
    await _createSession();
  }

  /// Opens one session at its intent composer (Screen 7 Sessions bottom
  /// sheet).
  void _openSession(String threadId) {
    GoRouter.maybeOf(context)?.push('/threads/$threadId?focus=intent');
  }

  /// Creates a session with the owner's shadow and opens it (Screen 7 New
  /// session; FEAT-004).
  Future<void> _createSession() async {
    if (_openingShadow) {
      return;
    }
    setState(() {
      _openingShadow = true;
      _shadowFailed = false;
    });
    final result = await ref
        .read(conversationsControllerProvider.notifier)
        .openOwnerShadow();
    if (!mounted) {
      return;
    }
    setState(() {
      _openingShadow = false;
      _shadowFailed = result.thread == null;
    });
    final created = result.thread;
    if (created != null) {
      _openSession(created.id);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final conversations = ref.watch(conversationsControllerProvider);
    final filter = ref.watch(conversationsFilterProvider);
    final data = conversations.value;
    final shadowName = data?.shadow?.name.trim() ?? '';

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.conversationsTitle,
        subtitle: l10n.conversationsSubtitle,
        actions: [
          IconButton(
            tooltip: l10n.conversationsSessionsTitle(
              shadowName.isEmpty ? l10n.threadYourShadow : shadowName,
            ),
            icon: const Icon(Icons.add),
            onPressed: data == null || _openingShadow
                ? null
                : () => _openSessions(data),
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
    // The owner-shadow conversation is pinned; the With friends section and
    // its filters read the friend threads alone (Screen 7).
    final friendThreads = [
      for (final item in data.threads)
        if (item.thread.kind != 'owner_shadow') item,
    ];
    final ownerThread = ownerShadowThread(data.threads);
    final counts = conversationCounts(friendThreads);
    final proposal = proposedThreadProposal(data.proposals);
    final spawned = spawnedThreadIds(data.proposals);
    final now = ref.watch(homeNowProvider);
    final approvalWaiting = data.approvals.any(
      (item) =>
          item.approval.status == 'pending' &&
          item.approval.expiresAt.isAfter(now) &&
          spawned.contains(item.action.threadId),
    );
    final shadowState = shadowRowStateFor(
      ownerThread: ownerThread,
      proposals: data.proposals,
      approvals: data.approvals,
      now: now,
    );
    // Screen 7's Visual Focus is the pinned row, so a screen that opens with
    // something waiting opens on Waiting instead of an empty Active tab. Once
    // the owner picks a tab, their choice holds.
    final tab = _choseTab || counts.waiting == 0
        ? filter.tab
        : ConversationsTab.waiting;
    final visible = filterConversationsBySection(
      friendThreads,
      tab: tab,
      query: filter.query,
    );
    final hasFriendThreads = friendThreads.isNotEmpty;
    final hasAnyConversation = data.threads.isNotEmpty;

    return Center(
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: maxWidth),
        child: !hasAnyConversation
            ? _empty(context, l10n, data)
            : ListView(
                padding: EdgeInsets.fromLTRB(
                  gutter,
                  spacing.space4,
                  gutter,
                  spacing.space6,
                ),
                children: [
                  if (data.offline) ...[
                    UmbraInlineNotice(
                      message: l10n.offlineNotice,
                      tone: UmbraNoticeTone.warning,
                      icon: Icons.cloud_off_outlined,
                    ),
                    SizedBox(height: spacing.space3),
                  ],
                  if (hasFriendThreads) ...[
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
                    SizedBox(height: spacing.space4),
                  ],
                  if (data.error) ...[
                    UmbraErrorState(
                      headline: l10n.conversationsError,
                      body: l10n.onboardingGenericError,
                      retryLabel: l10n.retryLabel,
                      onRetry: () => ref
                          .read(conversationsControllerProvider.notifier)
                          .retry(),
                    ),
                    SizedBox(height: spacing.space4),
                  ],
                  ConversationsShadowRow(
                    shadowName: data.shadow?.name,
                    state: shadowState,
                    ownerThread: ownerThread,
                    proposal: proposal,
                    waitingOnApproval: approvalWaiting,
                    failed: data.shadowError,
                    opening: _openingShadow,
                    now: now,
                    onOpen: () => _openShadow(data),
                    onRetry: () => ref
                        .read(conversationsControllerProvider.notifier)
                        .retryShadow(),
                  ),
                  if (_shadowFailed) ...[
                    SizedBox(height: spacing.space2),
                    UmbraInlineNotice(
                      message: l10n.conversationsShadowOpenError,
                      tone: UmbraNoticeTone.danger,
                      liveRegion: true,
                    ),
                  ],
                  SizedBox(height: spacing.space5),
                  Text(
                    l10n.conversationsWithFriends,
                    style: context.umbraType.heading2.copyWith(
                      color: context.umbraColors.textPrimary,
                    ),
                  ),
                  SizedBox(height: spacing.space3),
                  if (!hasFriendThreads)
                    _friendsEmpty(context, l10n, data)
                  else if (visible.isEmpty)
                    _noMatch(context, l10n, data)
                  else
                    for (var index = 0; index < visible.length; index++)
                      Padding(
                        padding: EdgeInsets.only(
                          bottom: index == visible.length - 1
                              ? 0
                              : spacing.space1,
                        ),
                        child: ConversationsThreadRow(
                          item: visible[index],
                          now: now,
                          currentUserId:
                              ref
                                  .watch(sessionStateProvider)
                                  .value
                                  ?.user
                                  ?.id ??
                              '',
                          focused: index == 0,
                          spawned:
                              spawned.contains(visible[index].thread.id),
                          shadowName: data.shadow?.name,
                          onOpen: () => GoRouter.maybeOf(context)?.push(
                            '/threads/${visible[index].thread.id}',
                          ),
                        ),
                      ),
                ],
              ),
      ),
    );
  }

  Widget _empty(
    BuildContext context,
    AppLocalizations l10n,
    ConversationsData data,
  ) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    final spacing = context.umbraSpace;
    final name = data.shadow?.name.trim() ?? '';
    final shadowName = name.isEmpty ? l10n.threadYourShadow : name;
    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(
        homeGutter(context),
        spacing.space5,
        homeGutter(context),
        spacing.space5,
      ),
      child: UmbraEmptyState(
        icon: Icons.forum_outlined,
        headline: l10n.conversationsEmptyHeadline,
        body: l10n.conversationsEmptyBodyShadow(shadowName),
        actionLabel: l10n.conversationsTalkToShadow(shadowName),
        onAction: () => _openShadow(data),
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

  /// The With friends section when the owner has no friend thread yet
  /// (Screen 7 With friends section Empty).
  Widget _friendsEmpty(
    BuildContext context,
    AppLocalizations l10n,
    ConversationsData data,
  ) {
    final spacing = context.umbraSpace;
    final name = data.shadow?.name.trim() ?? '';
    final shadowName = name.isEmpty ? l10n.threadYourShadow : name;
    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.conversationsFriendsEmpty(shadowName),
            style: context.umbraType.body.copyWith(
              color: context.umbraColors.textSecondary,
            ),
          ),
          SizedBox(height: spacing.space2),
          UmbraButton(
            label: l10n.conversationsTalkToShadow(shadowName),
            variant: UmbraButtonVariant.ghost,
            onPressed: () => _openShadow(data),
          ),
        ],
      ),
    );
  }

  /// A search or filter that matches no friend thread keeps the pinned row and
  /// offers the shadow conversation beside the clear-filter action (Screen 7
  /// No match).
  Widget _noMatch(
    BuildContext context,
    AppLocalizations l10n,
    ConversationsData data,
  ) {
    final spacing = context.umbraSpace;
    final name = data.shadow?.name.trim() ?? '';
    final shadowName = name.isEmpty ? l10n.threadYourShadow : name;
    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space4),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.conversationsNoMatchTitle,
            style: context.umbraType.heading2.copyWith(
              color: context.umbraColors.textPrimary,
            ),
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.conversationsNoMatchBody,
            style: context.umbraType.body.copyWith(
              color: context.umbraColors.textSecondary,
            ),
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.conversationsNoMatchShadow(shadowName),
            style: context.umbraType.body.copyWith(
              color: context.umbraColors.textSecondary,
            ),
          ),
          SizedBox(height: spacing.space3),
          Wrap(
            spacing: spacing.space2,
            runSpacing: spacing.space2,
            children: [
              UmbraButton(
                label: l10n.conversationsNoMatchAction,
                variant: UmbraButtonVariant.secondary,
                onPressed: _clearAll,
              ),
              UmbraButton(
                label: l10n.conversationsTalkToShadow(shadowName),
                variant: UmbraButtonVariant.ghost,
                onPressed: () => _openShadow(data),
              ),
            ],
          ),
        ],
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
