import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../../home/presentation/home_format.dart';
import '../../data/activity_models.dart';
import '../activity_format.dart';

/// The quiet status, category, and date filters above the Screen 15 log.
///
/// They sit below the app bar and never take the first view from the most
/// recent action. The selected pill uses the single dusk tint; every other pill
/// stays on the paper. Each row is a labelled group for screen readers. The
/// date row is last so the most recent action keeps the highest position the
/// three filter rows allow.
class ActionLogFilters extends StatelessWidget {
  const ActionLogFilters({
    super.key,
    required this.status,
    required this.category,
    required this.dateRange,
    required this.now,
    required this.onStatus,
    required this.onCategory,
    required this.onDateRange,
    required this.onCustomRange,
  });

  final ActionStatusFilter status;
  final ActionCategoryFilter category;
  final ActionDateRange dateRange;
  final DateTime now;
  final ValueChanged<ActionStatusFilter> onStatus;
  final ValueChanged<ActionCategoryFilter> onCategory;
  final ValueChanged<ActionDateRange> onDateRange;
  final VoidCallback onCustomRange;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _FilterGroup(
          label: l10n.activityFilterStatusLabel,
          children: [
            for (final value in ActionStatusFilter.values)
              _FilterPill(
                label: _statusLabel(l10n, value),
                selected: status == value,
                onTap: () => onStatus(value),
              ),
          ],
        ),
        SizedBox(height: spacing.space3),
        _FilterGroup(
          label: l10n.activityFilterCategoryLabel,
          children: [
            for (final value in ActionCategoryFilter.values)
              _FilterPill(
                label: _categoryLabel(l10n, value),
                selected: category == value,
                onTap: () => onCategory(value),
              ),
          ],
        ),
        SizedBox(height: spacing.space3),
        _FilterGroup(
          label: l10n.activityFilterDateLabel,
          // The five date ranges stay on screen instead of scrolling out of
          // reach: the custom range is the only path to a start and end date,
          // so it must not hide at the row's edge.
          wrap: true,
          children: [
            _FilterPill(
              label: l10n.activityFilterDateAll,
              selected: dateRange.preset == ActionDatePreset.allTime,
              onTap: () => onDateRange(const ActionDateRange.allTime()),
            ),
            _FilterPill(
              label: l10n.activityFilterDateToday,
              selected: dateRange.preset == ActionDatePreset.today,
              onTap: () => onDateRange(ActionDateRange.today(now)),
            ),
            _FilterPill(
              label: l10n.activityFilterDateLast7,
              selected: dateRange.preset == ActionDatePreset.last7Days,
              onTap: () => onDateRange(ActionDateRange.last7Days(now)),
            ),
            _FilterPill(
              label: l10n.activityFilterDateLast30,
              selected: dateRange.preset == ActionDatePreset.last30Days,
              onTap: () => onDateRange(ActionDateRange.last30Days(now)),
            ),
            _FilterPill(
              label: dateRange.preset == ActionDatePreset.custom
                  ? actionDateRangeLabel(l10n, dateRange)
                  : l10n.activityFilterDateCustom,
              selected: dateRange.preset == ActionDatePreset.custom,
              onTap: onCustomRange,
            ),
          ],
        ),
      ],
    );
  }

  String _statusLabel(AppLocalizations l10n, ActionStatusFilter value) {
    return switch (value) {
      ActionStatusFilter.all => l10n.activityFilterAll,
      ActionStatusFilter.pending => l10n.activityStatusPending,
      ActionStatusFilter.executed => l10n.activityStatusExecuted,
      ActionStatusFilter.failed => l10n.activityStatusFailed,
      ActionStatusFilter.undone => l10n.activityStatusUndone,
    };
  }

  String _categoryLabel(AppLocalizations l10n, ActionCategoryFilter value) {
    final contractValue = value.value;
    return contractValue == null
        ? l10n.activityFilterAll
        : actionCategoryLabel(l10n, contractValue);
  }
}

class _FilterGroup extends StatelessWidget {
  const _FilterGroup({
    required this.label,
    required this.children,
    this.wrap = false,
  });

  final String label;
  final List<Widget> children;

  /// Whether the values flow onto as many lines as they need instead of
  /// scrolling sideways. The status and category rows scroll because a long
  /// vocabulary would otherwise push the list too far down; the date row wraps
  /// because every range has to stay reachable.
  final bool wrap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    return Semantics(
      container: true,
      label: label,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: spacing.space1),
          if (wrap)
            Wrap(
              spacing: spacing.space2,
              runSpacing: spacing.space2,
              children: children,
            )
          else
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  for (var index = 0; index < children.length; index++) ...[
                    if (index > 0) SizedBox(width: spacing.space2),
                    children[index],
                  ],
                ],
              ),
            ),
        ],
      ),
    );
  }
}

class _FilterPill extends StatelessWidget {
  const _FilterPill({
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
    final radius = BorderRadius.circular(UmbraRadii.full);

    return Semantics(
      button: true,
      selected: selected,
      label: label,
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: radius,
            focusColor: colors.dusk100,
            child: ConstrainedBox(
              constraints: BoxConstraints(minHeight: sizing.buttonHeight),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: selected ? colors.dusk100 : colors.surface,
                  borderRadius: radius,
                  border: Border.all(
                    color: selected ? colors.dusk300 : colors.border,
                  ),
                ),
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: spacing.space3,
                    vertical: spacing.space2,
                  ),
                  child: Center(
                    widthFactor: 1,
                    child: Text(
                      label,
                      style: type.label.copyWith(
                        color: selected ? colors.dusk700 : colors.textSecondary,
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
