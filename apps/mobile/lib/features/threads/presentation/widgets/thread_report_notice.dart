import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/thread_models.dart';
import '../thread_format.dart';
import 'thread_notices.dart';

/// Screen 8 → Report status notice (FEAT-010).
///
/// Shows the latest report this viewer filed on the thread with its category,
/// filed time, case outcome, and a path to the reports section in Settings. A
/// closed case adds its resolution date; no state exposes review detail or the
/// other party's personal data. A failed read retries without taking the
/// conversation away.
class ThreadReportNotice extends StatelessWidget {
  const ThreadReportNotice({
    super.key,
    required this.report,
    required this.failed,
    required this.onRetry,
    required this.onOpenSettings,
  });

  final ThreadReportEntity? report;
  final bool failed;
  final VoidCallback onRetry;
  final VoidCallback onOpenSettings;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);

    if (failed) {
      return ThreadBanner(
        title: l10n.threadReportStatusErrorTitle,
        body: l10n.threadReportStatusErrorBody,
        tone: UmbraNoticeTone.warning,
        icon: Icons.flag_outlined,
        actionLabel: l10n.threadReportStatusRetry,
        onAction: onRetry,
        liveRegion: true,
      );
    }

    final report = this.report;
    if (report == null) {
      return const SizedBox.shrink();
    }

    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final status = report.status;
    final tone = switch (status) {
      'resolved' => UmbraNoticeTone.success,
      'triaged' => UmbraNoticeTone.warning,
      'dismissed' => UmbraNoticeTone.neutral,
      _ => UmbraNoticeTone.info,
    };
    final (background, border, foreground) = switch (tone) {
      UmbraNoticeTone.neutral => (colors.ink200, colors.ink300, colors.ink900),
      UmbraNoticeTone.success => (
        colors.sage100,
        colors.sage300,
        colors.sage700,
      ),
      UmbraNoticeTone.warning => (
        colors.clay100,
        colors.clay300,
        colors.clay700,
      ),
      _ => (colors.dusk100, colors.dusk300, colors.dusk700),
    };
    final resolvedAt = reportStatusClosed(status) ? report.resolvedAt : null;

    return Semantics(
      container: true,
      liveRegion: true,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: background,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          border: Border.all(color: border),
        ),
        child: Padding(
          padding: EdgeInsets.all(spacing.space4),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(
                    Icons.flag_outlined,
                    size: sizing.iconMd,
                    color: foreground,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: Text(
                      reportStatusTitle(l10n, status),
                      style: type.label.copyWith(color: foreground),
                    ),
                  ),
                ],
              ),
              SizedBox(height: spacing.space2),
              Text(
                reportStatusOutcome(l10n, status),
                style: type.body.copyWith(color: colors.textPrimary),
              ),
              SizedBox(height: spacing.space3),
              _ReportFact(
                label: l10n.threadReportStatusCategory,
                value: reportCategoryLabel(l10n, report.category),
              ),
              _ReportFact(
                label: l10n.threadReportStatusFiled,
                value: formatReportTimestamp(l10n, report.createdAt),
              ),
              if (resolvedAt != null)
                _ReportFact(
                  label: l10n.threadReportStatusResolvedOn,
                  value: formatReportTimestamp(l10n, resolvedAt),
                ),
              SizedBox(height: spacing.space2),
              TextButton(
                onPressed: onOpenSettings,
                style: TextButton.styleFrom(foregroundColor: foreground),
                child: Text(l10n.threadReportStatusSettingsLink),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ReportFact extends StatelessWidget {
  const _ReportFact({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Padding(
      padding: EdgeInsets.only(bottom: spacing.space1),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: spacing.space8 * 2,
            child: Text(
              label,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: type.caption.copyWith(color: colors.textPrimary),
            ),
          ),
        ],
      ),
    );
  }
}
