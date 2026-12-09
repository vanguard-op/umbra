import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme/umbra_theme.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../controllers/home_controller.dart';
import '../data/home_models.dart';
import '../data/home_providers.dart';
import '../data/home_selection.dart';
import 'home_format.dart';
import 'home_layout.dart';
import 'widgets/home_decision_card.dart';
import 'widgets/home_digest_card.dart';
import 'widgets/home_loading.dart';
import 'widgets/home_shadow_card.dart';
import 'widgets/home_thread_row.dart';

/// Screen 6: the decision surface.
///
/// The single approval that needs the owner owns the first view; active
/// threads sit beneath it as quiet rows. Each section carries its own failure
/// so a broken read never hides healthy content (FEAT-004, FEAT-007).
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
      if (screenEmpty)
        UmbraEmptyState(
          icon: Icons.nights_stay_outlined,
          headline: l10n.homeEmptyHeadline,
          body: l10n.homeEmptyBody,
          actionLabel: l10n.homeInviteAction,
          onAction: () => _open(context, '/friends/invite'),
        )
      else ...[
        if (approvalsFailed)
          UmbraErrorState(
            headline: l10n.homeApprovalsError,
            body: l10n.homeDecisionDetail,
            retryLabel: l10n.retryLabel,
            onRetry: () =>
                ref.read(homeControllerProvider.notifier).retryApprovals(),
          )
        else if (pending.isNotEmpty)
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
        if (pending.isNotEmpty || approvalsFailed)
          SizedBox(height: spacing.space6),
        _ActiveThreads(
          threads: recent,
          failed: threadsFailed,
          now: now,
          onRetry: () =>
              ref.read(homeControllerProvider.notifier).retryThreads(),
        ),
      ],
      SizedBox(height: spacing.space6),
      HomeShadowCard(
        shadowName: data.shadow?.name,
        thread: shadowThread,
        proposal: proposal,
        threadProposal: threadProposal,
        failed: data.shadowError,
        onRetry: () => ref.read(homeControllerProvider.notifier).retryShadow(),
        onOpen: (threadId) =>
            _openThread(context, threadId, focusIntent: true),
      ),
      SizedBox(height: spacing.space6),
      HomeDigestCard(
        digest: data.latestDigest,
        preference: data.digestPreference,
        digestError: data.digestError,
        timeZone:
            ref.watch(sessionStateProvider).value?.user?.timeZone ??
            'Etc/UTC',
        now: now,
        onRetryDigest: () =>
            ref.read(homeControllerProvider.notifier).retryDigest(),
        onOpenDigest: () => _open(context, '/digest'),
        onOpenSettings: () => _open(context, '/settings'),
      ),
    ];

    return _listFrame(context, children);
  }
}

class _ActiveThreads extends StatelessWidget {
  const _ActiveThreads({
    required this.threads,
    required this.failed,
    required this.now,
    required this.onRetry,
  });

  final List<ThreadListItem> threads;
  final bool failed;
  final DateTime now;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          runSpacing: spacing.space1,
          children: [
            Text(
              l10n.homeThreadsHeading,
              style: type.heading2.copyWith(
                color: context.umbraColors.textPrimary,
              ),
            ),
            TextButton(
              onPressed: () => _open(context, '/threads'),
              child: Text(l10n.homeThreadsAll),
            ),
          ],
        ),
        SizedBox(height: spacing.space3),
        if (failed)
          UmbraErrorState(
            headline: l10n.homeThreadsError,
            body: l10n.homeDecisionDetail,
            retryLabel: l10n.retryLabel,
            onRetry: onRetry,
          )
        else if (threads.isEmpty)
          // A Wrap keeps the empty line and its link from competing for one
          // row at the largest text scale.
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            runSpacing: spacing.space1,
            children: [
              Text(
                l10n.homeThreadsEmpty,
                style: context.umbraType.body.copyWith(
                  color: context.umbraColors.textSecondary,
                ),
              ),
              TextButton(
                onPressed: () => _open(context, '/friends'),
                child: Text(l10n.homeThreadsFriends),
              ),
            ],
          )
        else
          for (var index = 0; index < threads.length && index < 3; index++)
            HomeThreadRow(
              item: threads[index],
              now: now,
              onOpen: () => _openThread(context, threads[index].thread.id),
              showDivider: index < threads.length - 1 && index < 2,
            ),
      ],
    );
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
  GoRouter.maybeOf(context)?.push('/threads/$threadId$query');
}
