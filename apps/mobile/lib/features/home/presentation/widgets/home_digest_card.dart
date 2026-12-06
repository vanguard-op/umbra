import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/home_digest.dart';
import '../home_format.dart';

/// The secondary digest card on Home (Screen 6 Digest card, FEAT-012).
///
/// The decision card above owns the first view; this card stays quiet: three
/// counts for the day, the saved delivery time, and one link to the full
/// activity log. It never repeats a thread or action entity, only the counts
/// Home can compute from the reads it already performs.
class HomeDigestCard extends StatelessWidget {
  const HomeDigestCard({
    super.key,
    required this.summary,
    required this.digestHour,
    required this.digestFailed,
    required this.actionsFailed,
    required this.onRetryDigest,
    required this.onRetryActions,
    required this.onOpenSettings,
    required this.onOpenActivity,
  });

  final HomeDigestSummary summary;
  final int? digestHour;
  final bool digestFailed;
  final bool actionsFailed;
  final VoidCallback onRetryDigest;
  final VoidCallback onRetryActions;
  final VoidCallback onOpenSettings;
  final VoidCallback onOpenActivity;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Wrap(
            alignment: WrapAlignment.spaceBetween,
            crossAxisAlignment: WrapCrossAlignment.center,
            runSpacing: spacing.space1,
            children: [
              Text(
                l10n.homeDigestHeading,
                style: type.heading2.copyWith(color: colors.textPrimary),
              ),
              TextButton(
                onPressed: onOpenSettings,
                child: Text(l10n.homeDigestSettings),
              ),
            ],
          ),
          SizedBox(height: spacing.space1),
          if (digestFailed)
            UmbraInlineNotice(
              message: l10n.homeDigestError,
              tone: UmbraNoticeTone.warning,
              actionLabel: l10n.retryLabel,
              onAction: onRetryDigest,
            )
          else
            Text(
              digestHour == null
                  ? l10n.homeDigestOff
                  : l10n.homeDigestArrives(digestTimeLabel(l10n, digestHour!)),
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          SizedBox(height: spacing.space4),
          if (actionsFailed)
            UmbraInlineNotice(
              message: l10n.homeDigestActionsError,
              tone: UmbraNoticeTone.warning,
              actionLabel: l10n.retryLabel,
              onAction: onRetryActions,
            )
          else if (summary.hasActivity)
            _DigestCounts(summary: summary)
          else
            Text(
              l10n.homeDigestNothingToday,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          SizedBox(height: spacing.space3),
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton(
              onPressed: onOpenActivity,
              child: Text(l10n.homeDigestOpenActivity),
            ),
          ),
        ],
      ),
    );
  }
}

class _DigestCounts extends StatelessWidget {
  const _DigestCounts({required this.summary});

  final HomeDigestSummary summary;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Wrap(
      spacing: spacing.space6,
      runSpacing: spacing.space4,
      children: [
        _DigestCount(
          value: summary.executedActions,
          label: l10n.homeDigestActionsLabel,
          icon: Icons.task_alt,
        ),
        _DigestCount(
          value: summary.resolvedThreads,
          label: l10n.homeDigestResolvedLabel,
          icon: Icons.forum_outlined,
        ),
        _DigestCount(
          value: summary.pendingApprovals,
          label: l10n.homeDigestApprovalsLabel,
          icon: Icons.gavel_outlined,
        ),
      ],
    );
  }
}

class _DigestCount extends StatelessWidget {
  const _DigestCount({
    required this.value,
    required this.label,
    required this.icon,
  });

  final int value;
  final String label;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return Semantics(
      container: true,
      label: '$value $label',
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(icon, size: sizing.iconMd, color: colors.dusk700),
                SizedBox(width: spacing.space1),
                Text(
                  '$value',
                  style: type.heading2.copyWith(color: colors.textPrimary),
                ),
              ],
            ),
            SizedBox(height: spacing.space1),
            Text(
              label,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ],
        ),
      ),
    );
  }
}
