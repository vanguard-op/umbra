import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/digest_models.dart';
import '../digest_format.dart';

/// The secondary digest card on Home (Screen 6 Digest card, FEAT-012).
///
/// The decision card above owns the first view; this card stays quiet. It
/// names the newest digest with its category counts and when it was built,
/// states when it is held by quiet hours or failed to build, and opens the
/// digest. Before the first digest it names when the next one is due and opens
/// notification settings.
class HomeDigestCard extends StatelessWidget {
  const HomeDigestCard({
    super.key,
    required this.digest,
    required this.preference,
    required this.digestError,
    required this.timeZone,
    required this.now,
    required this.onRetryDigest,
    required this.onOpenDigest,
    required this.onOpenSettings,
  });

  final DigestView? digest;
  final DigestPreference? preference;
  final bool digestError;
  final String timeZone;
  final DateTime now;
  final VoidCallback onRetryDigest;
  final VoidCallback onOpenDigest;
  final VoidCallback onOpenSettings;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      onTap: digest == null ? null : onOpenDigest,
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
          if (digestError && digest != null) ...[
            UmbraInlineNotice(
              message: l10n.digestErrorHeadline,
              tone: UmbraNoticeTone.warning,
              actionLabel: l10n.retryLabel,
              onAction: onRetryDigest,
            ),
            SizedBox(height: spacing.space3),
          ],
          ..._body(context),
        ],
      ),
    );
  }

  List<Widget> _body(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final latest = digest;

    if (digestError && latest == null) {
      return [
        UmbraInlineNotice(
          message: l10n.digestErrorHeadline,
          tone: UmbraNoticeTone.warning,
          actionLabel: l10n.retryLabel,
          onAction: onRetryDigest,
        ),
      ];
    }

    if (latest == null) {
      final enabled = preference?.enabled ?? false;
      return [
        Text(
          enabled
              ? l10n.homeDigestNoDigest(
                  digestNextDueLabel(l10n, preference!, timeZone, now),
                )
              : l10n.homeDigestOff,
          style: type.body.copyWith(color: colors.textSecondary),
        ),
      ];
    }

    if (latest.failed) {
      return [
        UmbraInlineNotice(
          message: l10n.homeDigestFailed,
          tone: UmbraNoticeTone.warning,
          actionLabel: l10n.homeDigestOpenRetry,
          onAction: onOpenDigest,
        ),
      ];
    }

    final children = <Widget>[];
    if (latest.held) {
      final quietEnd = preference?.quietEnd;
      children.add(
        UmbraInlineNotice(
          message: quietEnd == null
              ? l10n.digestHeldNoticeGeneric
              : l10n.homeDigestHeld(quietEnd),
          tone: UmbraNoticeTone.info,
          icon: Icons.bedtime_outlined,
        ),
      );
      children.add(SizedBox(height: spacing.space4));
    }
    children.add(_DigestCounts(counts: latest.counts));
    children.add(SizedBox(height: spacing.space3));
    children.add(
      Text(
        l10n.homeDigestBuilt(
          formatInZone(latest.generatedAt, l10n.localeName, timeZone),
        ),
        style: type.caption.copyWith(color: colors.textSecondary),
      ),
    );
    children.add(SizedBox(height: spacing.space2));
    children.add(
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton(
          onPressed: onOpenDigest,
          child: Text(l10n.digestOpenDigest),
        ),
      ),
    );
    return children;
  }
}

class _DigestCounts extends StatelessWidget {
  const _DigestCounts({required this.counts});

  final DigestCounts counts;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Wrap(
      spacing: spacing.space6,
      runSpacing: spacing.space4,
      children: [
        _DigestCount(
          value: counts.executedAction,
          label: l10n.homeDigestActionsLabel,
          icon: Icons.task_alt,
        ),
        _DigestCount(
          value: counts.resolvedThread,
          label: l10n.homeDigestResolvedLabel,
          icon: Icons.forum_outlined,
        ),
        _DigestCount(
          value: counts.pendingApproval,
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
