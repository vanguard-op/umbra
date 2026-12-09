import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../../activity/activity_routes.dart';
import '../controllers/digest_screen_controller.dart';
import '../data/digest_models.dart';
import '../data/home_providers.dart';
import 'digest_format.dart';
import 'digest_routes.dart';
import 'home_layout.dart';
import 'widgets/digest_category_group.dart';
import 'widgets/digest_skeleton.dart';

/// Screen 27: what the owner's shadow did since the last digest, and the
/// approvals still waiting for a decision.
///
/// The waiting approvals lead the screen; resolved threads, executed actions,
/// and unfinished work follow with their counts. Every declared state is
/// composed here: loading, empty, empty day, held, failed, grouped, error,
/// offline, stale approval, unavailable item, and a single digest with no
/// earlier selector (FEAT-012, Flow 11).
class DigestScreen extends ConsumerStatefulWidget {
  const DigestScreen({super.key, this.digestId});

  /// The digest the route names; null opens the newest.
  final String? digestId;

  @override
  ConsumerState<DigestScreen> createState() => _DigestScreenState();
}

class _DigestScreenState extends ConsumerState<DigestScreen> {
  /// Categories the owner opened in the Grouped state.
  final _expanded = <String>{};

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final async = ref.watch(
      digestScreenControllerProvider(widget.digestId),
    );

    return UmbraScaffold(
      appBar: UmbraAppBar(
        title: l10n.digestTitle,
        leading: IconButton(
          tooltip: l10n.backLabel,
          icon: const BackButtonIcon(),
          onPressed: _leave,
        ),
      ),
      body: async.when(
        loading: () => _frame(context, const DigestSkeleton()),
        error: (error, stack) => _frame(
          context,
          UmbraErrorState(
            headline: l10n.digestErrorHeadline,
            body: l10n.digestErrorBody,
            retryLabel: l10n.retryLabel,
            onRetry: _retry,
          ),
        ),
        data: (data) => RefreshIndicator(
          onRefresh: () async {
            await ref
                .read(
                  digestScreenControllerProvider(widget.digestId).notifier,
                )
                .retry();
          },
          child: _frame(context, _content(context, data)),
        ),
      ),
    );
  }

  void _leave() {
    final router = GoRouter.maybeOf(context);
    if (router == null) {
      return;
    }
    if (router.canPop()) {
      router.pop();
    } else {
      router.go(AppRoute.home.path);
    }
  }

  void _retry() {
    ref
        .read(digestScreenControllerProvider(widget.digestId).notifier)
        .retry();
  }

  Widget _content(BuildContext context, DigestScreenData data) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final colors = context.umbraColors;
    final timeZone =
        ref.watch(sessionStateProvider).value?.user?.timeZone ?? 'Etc/UTC';
    final now = ref.watch(homeNowProvider);

    if (data.failed && data.digest == null) {
      return UmbraErrorState(
        headline: l10n.digestErrorHeadline,
        body: l10n.digestErrorBody,
        retryLabel: l10n.retryLabel,
        onRetry: _retry,
      );
    }

    final digest = data.digest;
    if (digest == null) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (data.offline) ...[
            UmbraInlineNotice(
              message: l10n.digestOfflineNotice,
              tone: UmbraNoticeTone.warning,
              icon: Icons.cloud_off_outlined,
            ),
            SizedBox(height: spacing.space5),
          ],
          UmbraEmptyState(
            icon: Icons.nights_stay_outlined,
            headline: l10n.digestEmptyHeadline,
            body: digestNextDueLabel(l10n, data.preference, timeZone, now),
            actionLabel: l10n.digestEmptyAction,
            onAction: () => GoRouter.maybeOf(context)?.push('/settings'),
          ),
        ],
      );
    }

    final children = <Widget>[
      if (data.offline) ...[
        UmbraInlineNotice(
          message: l10n.digestOfflineNotice,
          tone: UmbraNoticeTone.warning,
          icon: Icons.cloud_off_outlined,
        ),
        SizedBox(height: spacing.space5),
      ],
      if (data.failed) ...[
        UmbraInlineNotice(
          message: l10n.digestErrorBody,
          tone: UmbraNoticeTone.warning,
          actionLabel: l10n.retryLabel,
          onAction: _retry,
        ),
        SizedBox(height: spacing.space5),
      ],
    ];

    if (data.emptyDay) {
      children.add(
        Text(
          l10n.digestEmptyDayHeadline,
          style: type.heading1.copyWith(color: colors.textPrimary),
        ),
      );
      children.add(SizedBox(height: spacing.space1));
      children.add(
        Text(
          l10n.digestEmptyDayBody,
          style: type.body.copyWith(color: colors.textSecondary),
        ),
      );
      children.add(SizedBox(height: spacing.space6));
      children.add(
        Text(
          l10n.digestLastDigest,
          style: type.heading2.copyWith(color: colors.textPrimary),
        ),
      );
      children.add(SizedBox(height: spacing.space3));
    }

    children.addAll([
      Text(
        digestPeriodLabel(l10n, digest, timeZone),
        style: type.heading2.copyWith(color: colors.textPrimary),
      ),
      SizedBox(height: spacing.space1),
      Text(
        digestBuiltLabel(l10n, digest, timeZone),
        style: type.body.copyWith(color: colors.textSecondary),
      ),
    ]);

    if (digest.held) {
      children.add(SizedBox(height: spacing.space4));
      final quietEnd = data.preference.quietEnd;
      children.add(
        UmbraInlineNotice(
          message: quietEnd == null
              ? l10n.digestHeldNoticeGeneric
              : l10n.digestHeldNotice(quietEnd),
          tone: UmbraNoticeTone.info,
          icon: Icons.bedtime_outlined,
        ),
      );
    }

    if (digest.failed) {
      children.add(SizedBox(height: spacing.space4));
      children.add(
        UmbraInlineNotice(
          message: l10n.digestFailedNotice,
          tone: UmbraNoticeTone.warning,
          actionLabel: l10n.digestRetry,
          onAction: () => ref
              .read(
                digestScreenControllerProvider(widget.digestId).notifier,
              )
              .rebuild(),
        ),
      );
    } else {
      children.add(SizedBox(height: spacing.space5));
      children.addAll(_groups(context, data, now));
    }

    if (data.hasEarlier) {
      children.add(SizedBox(height: spacing.space6));
      children.add(
        Text(
          l10n.digestEarlierHeading,
          style: type.heading2.copyWith(color: colors.textPrimary),
        ),
      );
      children.add(SizedBox(height: spacing.space2));
      children.add(
        Wrap(
          spacing: spacing.space2,
          runSpacing: spacing.space2,
          children: [
            for (final earlier in data.earlier)
              TextButton(
                onPressed: () => GoRouter.maybeOf(
                  context,
                )?.push(DigestRoutes.forDigest(earlier.id)),
                child: Text(digestEarlierLabel(l10n, earlier, timeZone)),
              ),
          ],
        ),
      );
    }

    children.add(SizedBox(height: spacing.space6));
    children.add(
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton.icon(
          onPressed: () => GoRouter.maybeOf(
            context,
          )?.go(digestActionLogLocation(digest, timeZone)),
          icon: const Icon(Icons.history),
          label: Text(l10n.digestFullLog),
        ),
      ),
    );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: children,
    );
  }

  List<Widget> _groups(
    BuildContext context,
    DigestScreenData data,
    DateTime now,
  ) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final rowsByCategory = <String, List<DigestRow>>{};
    for (final row in data.rows) {
      rowsByCategory.putIfAbsent(row.item.category, () => []).add(row);
    }
    final groups = <Widget>[];
    for (final category in digestCategoryOrder) {
      final rows = rowsByCategory[category];
      if (rows == null || rows.isEmpty) {
        continue;
      }
      final primary = category == 'pending_approval';
      groups.add(
        DigestCategoryGroup(
          category: category,
          count: rows.length,
          rows: rows,
          grouped: data.grouped,
          expanded: primary || _expanded.contains(category),
          primary: primary,
          now: now,
          onToggle: primary
              ? null
              : () {
                  setState(() {
                    if (!_expanded.add(category)) {
                      _expanded.remove(category);
                    }
                  });
                },
          onOpen: (row) => _openRow(context, row),
        ),
      );
      groups.add(SizedBox(height: spacing.space5));
    }
    if (data.grouped) {
      groups.insert(
        0,
        Padding(
          padding: EdgeInsets.only(bottom: spacing.space3),
          child: Text(
            l10n.digestGroupedHint,
            style: context.umbraType.caption.copyWith(
              color: context.umbraColors.textSecondary,
            ),
          ),
        ),
      );
    }
    return groups;
  }

  void _openRow(BuildContext context, DigestRow row) {
    if (!row.isReady) {
      return;
    }
    final router = GoRouter.maybeOf(context);
    if (router == null) {
      return;
    }
    final target = Uri.encodeComponent(row.item.targetId);
    if (row.item.targetType == 'thread') {
      router.push('/threads/$target');
    } else {
      router.push(ActivityRoutes.detail(row.item.targetId));
    }
  }

  Widget _frame(BuildContext context, Widget child) {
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
