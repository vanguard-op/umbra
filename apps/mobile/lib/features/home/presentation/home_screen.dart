import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../controllers/home_controller.dart';
import '../data/home_providers.dart';
import '../data/home_selection.dart';
import 'home_format.dart';
import 'home_layout.dart';
import 'widgets/home_decision_card.dart';
import 'widgets/home_digest_card.dart';
import 'widgets/home_loading.dart';
import 'widgets/home_section_header.dart';
import 'widgets/home_shadow_card.dart';
import 'widgets/home_thread_row.dart';

/// Screen 6: the decision surface.
///
/// The single approval that needs the owner owns the first view, the owner's
/// shadow follows as the way to state an intent, and recent conversations and
/// the digest stay quiet beneath them. Each section carries its own failure so
/// a broken read never hides healthy content (FEAT-004, FEAT-007, FEAT-012).
class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final home = ref.watch(homeControllerProvider);
    final ownerName = ref.watch(sessionStateProvider).value?.user?.displayName;

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: homeGreetingLine(l10n, ownerName),
        subtitle: l10n.homeSubtitle,
        actions: [
          IconButton(
            tooltip: l10n.settingsTitle,
            icon: const Icon(Icons.settings_outlined),
            onPressed: () => _open(context, '/settings'),
          ),
        ],
      ),
      body: home.when(
        loading: () => _frame(context, child: const HomeLoading()),
        error: (error, stack) => _frame(
          context,
          child: UmbraErrorState(
            headline: l10n.homeGenericError,
            body: l10n.onboardingGenericError,
            retryLabel: l10n.retryLabel,
            onRetry: () => ref.invalidate(homeControllerProvider),
          ),
        ),
        data: (data) => RefreshIndicator(
          onRefresh: () async {
            ref.invalidate(homeControllerProvider);
            await ref.read(homeControllerProvider.future);
          },
          child: _HomeBody(data: data),
        ),
      ),
    );
  }

  Widget _frame(BuildContext context, {required Widget child}) {
    final spacing = context.umbraSpace;
    final gutter = homeGutter(context);
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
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

class _HomeBody extends ConsumerWidget {
  const _HomeBody({required this.data});

  final HomeData data;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final now = ref.watch(homeNowProvider);
    final pending = pendingApprovals(data.approvals, now);
    final recent = recentThreads(data.threads, now);
    final approvalsFailed = data.approvalsError;
    final threadsFailed = data.threadsError;
    final shadowThread = ownerShadowThread(data.threads);
    final proposal = shadowProposal(data.memories, thread: shadowThread);
    final threadProposal = proposedThreadProposal(data.proposals);
    // The declared Empty state counts threads with other people, approvals,
    // and a memory waiting for confirmation; the Your shadow card itself is
    // always on the screen (Screen 6 Empty).
    final hasOtherThread = data.threads.any(
      (item) => item.thread.kind != 'owner_shadow',
    );
    final screenEmpty =
        !hasOtherThread &&
        data.approvals.isEmpty &&
        proposal == null &&
        threadProposal == null &&
        !approvalsFailed &&
        !threadsFailed;

    final children = <Widget>[
      if (data.offline) ...[
        UmbraInlineNotice(
          message: l10n.offlineNotice,
          tone: UmbraNoticeTone.warning,
          icon: Icons.cloud_off_outlined,
        ),
        SizedBox(height: spacing.space5),
      ],
      if (approvalsFailed) ...[
        HomeSectionHeader(title: l10n.homeDecisionLabel),
        SizedBox(height: spacing.space3),
        UmbraErrorState(
          headline: l10n.homeApprovalsError,
          body: l10n.homeDecisionDetail,
          retryLabel: l10n.retryLabel,
          onRetry: () =>
              ref.read(homeControllerProvider.notifier).retryApprovals(),
        ),
        SizedBox(height: spacing.space6),
      ] else if (pending.isNotEmpty) ...[
        HomeSectionHeader(title: l10n.homeDecisionLabel),
        SizedBox(height: spacing.space3),
        HomeDecisionCard(
          item: pending.first,
          pendingCount: pending.length,
          now: now,
          onOpen: () => _openThread(
            context,
            pending.first.action.threadId,
            openApproval: true,
          ),
        ),
        SizedBox(height: spacing.space6),
      ] else if (screenEmpty) ...[
        // Nothing needs a decision yet; the shadow card below keeps the first
        // view intent-first instead of letting an empty thread list own it
        // (Screen 6 Empty).
        UmbraEmptyState(
          icon: Icons.nights_stay_outlined,
          headline: l10n.homeEmptyHeadline,
          body: l10n.homeEmptyBody,
          actionLabel: l10n.homeInviteAction,
          onAction: () => _open(context, '/friends/invite'),
        ),
        SizedBox(height: spacing.space6),
      ],
      HomeSectionHeader(title: l10n.homeShadowHeading),
      SizedBox(height: spacing.space3),
      HomeShadowCard(
        shadowName: data.shadow?.name,
        thread: shadowThread,
        proposal: proposal,
        threadProposal: threadProposal,
        failed: data.shadowError,
        onRetry: () => ref.read(homeControllerProvider.notifier).retryShadow(),
        onOpen: (threadId) => _openThread(context, threadId, focusIntent: true),
      ),
      if (recent.isNotEmpty || threadsFailed) ...[
        SizedBox(height: spacing.space6),
        HomeSectionHeader(
          title: l10n.homeThreadsHeading,
          actionLabel: l10n.homeThreadsAll,
          onAction: () => _open(context, '/threads'),
        ),
        SizedBox(height: spacing.space3),
        if (threadsFailed)
          UmbraErrorState(
            headline: l10n.homeThreadsError,
            body: l10n.homeDecisionDetail,
            retryLabel: l10n.retryLabel,
            onRetry: () =>
                ref.read(homeControllerProvider.notifier).retryThreads(),
          )
        else
          for (var index = 0; index < recent.length && index < 3; index++)
            HomeThreadRow(
              item: recent[index],
              now: now,
              onOpen: () => _openThread(context, recent[index].thread.id),
              showDivider: index < recent.length - 1 && index < 2,
            ),
      ],
      SizedBox(height: spacing.space6),
      HomeSectionHeader(
        title: l10n.homeDigestHeading,
        actionLabel: l10n.homeDigestSettings,
        onAction: () => _open(context, '/settings'),
      ),
      SizedBox(height: spacing.space3),
      HomeDigestCard(
        digest: data.latestDigest,
        preference: data.digestPreference,
        digestError: data.digestError,
        timeZone:
            ref.watch(sessionStateProvider).value?.user?.timeZone ?? 'Etc/UTC',
        now: now,
        onRetryDigest: () =>
            ref.read(homeControllerProvider.notifier).retryDigest(),
        onOpenDigest: () => _open(context, '/digest'),
      ),
    ];

    return _listFrame(context, children);
  }
}

Widget _listFrame(BuildContext context, List<Widget> children) {
  final spacing = context.umbraSpace;
  final gutter = homeGutter(context);
  return ListView(
    physics: const AlwaysScrollableScrollPhysics(),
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
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: children,
          ),
        ),
      ),
    ],
  );
}

void _open(BuildContext context, String location) {
  GoRouter.maybeOf(context)?.go(location);
}

void _openThread(
  BuildContext context,
  String threadId, {
  bool openApproval = false,
  bool focusIntent = false,
}) {
  final query = openApproval
      ? '?approval=1'
      : focusIntent
      ? '?focus=intent'
      : '';
  // The thread route sits inside the Conversations branch, so going there
  // selects that branch and Back returns to the conversation list instead of
  // leaving the owner on Home (Screen 6 Exit Points).
  GoRouter.maybeOf(context)?.go('/threads/$threadId$query');
}
