import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/settings_format.dart';
import '../../data/settings_models.dart';

/// Screen 18 → Reports section (FEAT-010).
///
/// Lists the reports the viewer filed newest first with the outcome each case
/// reached, and opens the conversation when its thread still exists. Loading,
/// empty, error, and offline each render in place without taking the profile,
/// notification, or device sections away.
class ReportsSection extends StatelessWidget {
  const ReportsSection({
    super.key,
    required this.reports,
    required this.threadNames,
    required this.loading,
    required this.failed,
    required this.offline,
    required this.onRetry,
  });

  final List<ReportView>? reports;
  final Map<String, String> threadNames;
  final bool loading;
  final bool failed;
  final bool offline;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final list = reports ?? const <ReportView>[];

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            l10n.settingsReportsHeading,
            style: type.heading2.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space1),
          Text(
            l10n.settingsReportsIntro,
            style: type.body.copyWith(color: colors.textSecondary),
          ),
          if (offline) ...[
            SizedBox(height: spacing.space3),
            UmbraInlineNotice(
              message: l10n.settingsReportsOfflineBody,
              tone: UmbraNoticeTone.info,
              liveRegion: true,
            ),
          ],
          SizedBox(height: spacing.space4),
          if (loading)
            _ReportsSkeleton()
          else if (failed) ...[
            UmbraErrorState(
              headline: l10n.settingsReportsErrorTitle,
              body: l10n.settingsReportsErrorBody,
              retryLabel: l10n.settingsReportsRetry,
              onRetry: onRetry,
            ),
            if (list.isNotEmpty) ...[
              SizedBox(height: spacing.space3),
              for (var index = 0; index < list.length; index++)
                _ReportRow(
                  report: list[index],
                  threadName: _threadName(l10n, list[index]),
                  showDivider: index < list.length - 1,
                ),
            ],
          ] else if (list.isEmpty)
            Text(
              l10n.settingsReportsEmpty,
              style: type.body.copyWith(color: colors.textSecondary),
            )
          else
            for (var index = 0; index < list.length; index++)
              _ReportRow(
                report: list[index],
                threadName: _threadName(l10n, list[index]),
                showDivider: index < list.length - 1,
              ),
        ],
      ),
    );
  }

  String _threadName(AppLocalizations l10n, ReportView report) {
    final threadId = report.threadId;
    if (threadId == null) {
      return l10n.settingsReportsThreadFallback;
    }
    return threadNames[threadId] ?? l10n.settingsReportsThreadFallback;
  }
}

class _ReportRow extends StatelessWidget {
  const _ReportRow({
    required this.report,
    required this.threadName,
    required this.showDivider,
  });

  final ReportView report;
  final String threadName;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final threadId = report.threadId;
    final tone = switch (report.status) {
      'resolved' => UmbraBadgeTone.success,
      'triaged' => UmbraBadgeTone.warning,
      'dismissed' => UmbraBadgeTone.neutral,
      _ => UmbraBadgeTone.info,
    };

    final content = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                threadName,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: type.label.copyWith(color: colors.textPrimary),
              ),
            ),
            SizedBox(width: spacing.space2),
            UmbraBadge(
              label: reportStatusLabel(l10n, report.status),
              tone: tone,
            ),
          ],
        ),
        SizedBox(height: spacing.space1),
        Text(
          reportOutcome(l10n, report.status),
          style: type.body.copyWith(color: colors.textSecondary),
        ),
        SizedBox(height: spacing.space2),
        _ReportFact(
          label: l10n.settingsReportsCategoryLabel,
          value: reportCategoryLabel(l10n, report.category),
        ),
        _ReportFact(
          label: l10n.settingsReportsFiledLabel,
          value: formatReportTimestamp(report.createdAt, l10n.localeName),
        ),
        if (report.closed && report.resolvedAt != null)
          _ReportFact(
            label: l10n.settingsReportsResolvedLabel,
            value: formatReportTimestamp(report.resolvedAt!, l10n.localeName),
          ),
      ],
    );

    final row = Padding(
      padding: EdgeInsets.symmetric(vertical: spacing.space3),
      child: threadId == null
          ? content
          : Semantics(
              button: true,
              child: InkWell(
                onTap: () =>
                    GoRouter.maybeOf(context)
                        ?.push('/threads/${Uri.encodeComponent(threadId)}'),
                borderRadius: BorderRadius.circular(UmbraRadii.sm),
                child: content,
              ),
            ),
    );

    if (!showDivider) {
      return row;
    }
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        row,
        Divider(height: spacing.space1, color: colors.border),
      ],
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
            width: spacing.space8,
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

class _ReportsSkeleton extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      label: l10n.settingsReportsLoading,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            for (var index = 0; index < 3; index++) ...[
              if (index > 0) SizedBox(height: spacing.space4),
              Row(
                children: [
                  Expanded(
                    child: UmbraSkeleton(
                      height: spacing.space3,
                      borderRadius: UmbraRadii.sm,
                    ),
                  ),
                  SizedBox(width: spacing.space3),
                  UmbraSkeleton(
                    height: sizing.iconSm,
                    width: spacing.space8,
                    borderRadius: UmbraRadii.sm,
                  ),
                ],
              ),
              SizedBox(height: spacing.space2),
              FractionallySizedBox(
                widthFactor: 0.7,
                alignment: Alignment.centerLeft,
                child: UmbraSkeleton(height: sizing.iconSm),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
