import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/widgets/umbra_state_views.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../../settings/settings_routes.dart';
import '../controllers/home_controller.dart';
import '../data/home_models.dart';
import '../data/home_providers.dart';
import '../data/home_selection.dart';
import 'widgets/approval_decision_card.dart';
import 'widgets/thread_row.dart';

/// Screen 6: Home.
///
/// The single card that needs a decision owns the first view; active threads
/// stay quiet beneath it. The greeting names the owner and carries the settings
/// action, the invitation action waits in the header until the empty state
/// makes it the one next step, and the digest card arrives with FEAT-012.
class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final data = ref.watch(homeControllerProvider);
    final now = ref.watch(homeNowProvider);
    final displayName = ref
        .watch(sessionStateProvider)
        .value
        ?.user
        ?.displayName;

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
            loading: () => _HomeSkeleton(horizontal: horizontal),
            error: (error, stack) => _HomeFailure(
              horizontal: horizontal,
              onRetry: () => ref.invalidate(homeControllerProvider),
            ),
            data: (value) => _HomeContent(
              data: value,
              displayName: displayName,
              now: now,
              horizontal: horizontal,
            ),
          ),
        ),
      ),
    );
  }
}

class _HomeContent extends ConsumerWidget {
  const _HomeContent({
    required this.data,
    required this.displayName,
    required this.now,
    required this.horizontal,
  });

  final HomeData data;
  final String? displayName;
  final DateTime now;
  final double horizontal;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    final gap = space.space4;
    final pending = pendingApprovals(data.approvals, now);
    final recent = recentThreads(data.threads, now).take(5).toList();
    final healthy = !data.approvalsError && !data.threadsError;
    final isEmpty = healthy && pending.isEmpty && recent.isEmpty;

    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(
        horizontal,
        space.space5,
        horizontal,
        space.space8,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _Greeting(
            displayName: displayName,
            showInvite: !isEmpty,
            onInvite: () => context.go(AppRoute.friends.path),
            onSettings: () => context.push(SettingsRoutes.settings),
          ),
          if (data.offline) ...[
            SizedBox(height: space.space4),
            UmbraOfflineNotice(message: l10n.offlineNotice),
          ],
          SizedBox(height: space.space5),
          if (isEmpty)
            UmbraEmptyState(
              icon: Icons.nights_stay_outlined,
              headline: l10n.homeEmptyHeadline,
              body: l10n.homeEmptyBody,
              actionLabel: l10n.homeInviteAction,
              onAction: () => context.go(AppRoute.friends.path),
            )
          else ...[
            if (data.approvalsError && !data.offline)
              Padding(
                padding: EdgeInsets.only(bottom: gap),
                child: UmbraInlineError(
                  message: l10n.homeApprovalsError,
                  retryLabel: l10n.retryLabel,
                  onRetry: () => ref
                      .read(homeControllerProvider.notifier)
                      .retryApprovals(),
                ),
              )
            else if (pending.isNotEmpty)
              ApprovalDecisionCard(
                item: pending.first,
                pendingCount: pending.length,
                now: now,
                threadKind: _kindFor(
                  data.threads,
                  pending.first.action.threadId,
                ),
              ),
            SizedBox(height: space.space6),
            _ActiveThreads(
              threads: recent,
              error: data.threadsError && !data.offline,
              now: now,
              onRetry: () =>
                  ref.read(homeControllerProvider.notifier).retryThreads(),
            ),
          ],
        ],
      ),
    );
  }

  String? _kindFor(List<ThreadListItem> threads, String threadId) {
    for (final item in threads) {
      if (item.thread.id == threadId) {
        return item.thread.kind;
      }
    }
    return null;
  }
}

class _Greeting extends StatelessWidget {
  const _Greeting({
    required this.displayName,
    required this.showInvite,
    required this.onInvite,
    required this.onSettings,
  });

  final String? displayName;
  final bool showInvite;
  final VoidCallback onInvite;
  final VoidCallback onSettings;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final name = displayName;
    final greeting = name == null || name.isEmpty
        ? l10n.homeGreetingFallback
        : l10n.homeGreeting(name);

    // The greeting and the quiet invite action stack so a long display name or
    // the largest system text scale wraps instead of squeezing the button. The
    // settings action sits on the greeting line as the app bar's one action.
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              child: Semantics(
                header: true,
                child: Text(
                  greeting,
                  style: tokens.typography.display2.copyWith(
                    color: colors.textPrimary,
                  ),
                ),
              ),
            ),
            SizedBox(width: space.space2),
            IconButton(
              tooltip: l10n.settingsTitle,
              onPressed: onSettings,
              icon: const Icon(Icons.settings_outlined),
            ),
          ],
        ),
        SizedBox(height: space.space2),
        Text(
          l10n.homeSubtitle,
          style: tokens.typography.body.copyWith(color: colors.textSecondary),
        ),
        if (showInvite) ...[
          SizedBox(height: space.space3),
          Align(
            alignment: Alignment.centerRight,
            child: OutlinedButton(
              onPressed: onInvite,
              child: Text(l10n.homeInviteAction),
            ),
          ),
        ],
      ],
    );
  }
}

class _ActiveThreads extends StatelessWidget {
  const _ActiveThreads({
    required this.threads,
    required this.error,
    required this.now,
    required this.onRetry,
  });

  final List<ThreadListItem> threads;
  final bool error;
  final DateTime now;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final inset = space.space4;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: space.space3,
          runSpacing: space.space1,
          children: [
            Semantics(
              header: true,
              child: Text(
                l10n.homeThreadsHeading,
                style: tokens.typography.heading2.copyWith(
                  color: colors.textPrimary,
                ),
              ),
            ),
            TextButton(
              onPressed: () => context.go(AppRoute.conversations.path),
              child: Text(l10n.homeThreadsAll),
            ),
          ],
        ),
        SizedBox(height: space.space2),
        if (error)
          UmbraInlineError(
            message: l10n.homeThreadsError,
            retryLabel: l10n.retryLabel,
            onRetry: onRetry,
          )
        else if (threads.isEmpty)
          Container(
            padding: EdgeInsets.all(inset),
            decoration: BoxDecoration(
              color: colors.surfaceSecondary,
              borderRadius: BorderRadius.circular(UmbraRadii.md),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  l10n.homeThreadsEmpty,
                  style: tokens.typography.body.copyWith(
                    color: colors.textSecondary,
                  ),
                ),
                SizedBox(height: space.space1),
                TextButton(
                  onPressed: () => context.go(AppRoute.friends.path),
                  child: Text(l10n.homeThreadsFriends),
                ),
              ],
            ),
          )
        else
          for (final item in threads) ...[
            ThreadRow(item: item, now: now, compact: true),
            SizedBox(height: space.space3),
          ],
      ],
    );
  }
}

class _HomeSkeleton extends StatelessWidget {
  const _HomeSkeleton({required this.horizontal});

  final double horizontal;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final space = tokens.spacing;
    final inset = space.space5;

    return Semantics(
      label: l10n.loadingLabel,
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
          Container(
            padding: EdgeInsets.all(inset),
            decoration: BoxDecoration(
              color: tokens.colors.surfaceSecondary,
              borderRadius: BorderRadius.circular(UmbraRadii.lg),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                UmbraSkeletonBox(height: space.space3, width: space.space8),
                SizedBox(height: space.space3),
                UmbraSkeletonBox(height: space.space5, width: space.space8 * 3),
                SizedBox(height: space.space2),
                UmbraSkeletonBox(height: space.space3, width: space.space8 * 2),
                SizedBox(height: space.space4),
                UmbraSkeletonBox(
                  height: tokens.sizing.buttonHeight,
                  width: space.space8 * 3,
                ),
              ],
            ),
          ),
          SizedBox(height: space.space6),
          UmbraSkeletonBox(height: space.space5, width: space.space8 * 2),
          SizedBox(height: space.space3),
          UmbraListSkeleton(label: l10n.loadingLabel, rows: 3),
        ],
      ),
    );
  }
}

class _HomeFailure extends StatelessWidget {
  const _HomeFailure({required this.horizontal, required this.onRetry});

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
          headline: l10n.homeGenericError,
          actionLabel: l10n.retryLabel,
          onAction: onRetry,
        ),
      ],
    );
  }
}
