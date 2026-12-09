import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/activity_models.dart';
import '../activity_format.dart';

/// The one compact filter toolbar above the Screen 15 log (FEAT-008,
/// Screen 15).
///
/// A Filters pill names how many filters apply, followed by a removable chip
/// for each applied status, category, and date range, and Clear when any filter
/// is set. The pills scroll sideways inside a single row so a long filter set
/// never wraps, clips, or pushes the most recent action out of the first view.
class ActionLogFilters extends StatelessWidget {
  const ActionLogFilters({
    super.key,
    required this.filters,
    required this.now,
    required this.onOpen,
    required this.onChanged,
  });

  final ActionFilterSelection filters;
  final DateTime now;
  final VoidCallback onOpen;
  final ValueChanged<ActionFilterSelection> onChanged;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    final chips = <Widget>[
      if (filters.status.isActive)
        _AppliedFilterChip(
          key: const ValueKey('activity-filter-chip-status'),
          label: actionStatusFilterLabel(l10n, filters.status),
          removeLabel: l10n.activityFilterRemove(
            actionStatusFilterLabel(l10n, filters.status),
          ),
          onRemove: () =>
              onChanged(filters.copyWith(status: ActionStatusFilter.all)),
        ),
      if (filters.category != ActionCategoryFilter.all)
        _AppliedFilterChip(
          key: const ValueKey('activity-filter-chip-category'),
          label: actionCategoryFilterLabel(l10n, filters.category),
          removeLabel: l10n.activityFilterRemove(
            actionCategoryFilterLabel(l10n, filters.category),
          ),
          onRemove: () =>
              onChanged(filters.copyWith(category: ActionCategoryFilter.all)),
        ),
      if (filters.dateRange.isActive)
        _AppliedFilterChip(
          key: const ValueKey('activity-filter-chip-date'),
          label: actionDateRangeLabel(l10n, filters.dateRange),
          removeLabel: l10n.activityFilterRemove(
            actionDateRangeLabel(l10n, filters.dateRange),
          ),
          onRemove: () => onChanged(
            filters.copyWith(dateRange: const ActionDateRange.allTime()),
          ),
        ),
    ];

    // One row that scrolls sideways: at the largest text scale the Filters
    // pill itself is wider than the device, so the pill and the chips share
    // the same scrollable track instead of clipping or wrapping.
    return SingleChildScrollView(
      key: const ValueKey('activity-filter-toolbar'),
      scrollDirection: Axis.horizontal,
      child: Row(
        children: [
          _FiltersPill(
            key: const ValueKey('activity-filter-open'),
            count: filters.appliedCount,
            onTap: onOpen,
          ),
          if (chips.isNotEmpty || filters.isActive)
            SizedBox(width: spacing.space2),
          for (var index = 0; index < chips.length; index++) ...[
            if (index > 0) SizedBox(width: spacing.space2),
            chips[index],
          ],
          if (filters.isActive) ...[
            if (chips.isNotEmpty) SizedBox(width: spacing.space2),
            _ClearAction(
              key: const ValueKey('activity-filter-clear'),
              onTap: () => onChanged(const ActionFilterSelection.all()),
            ),
          ],
        ],
      ),
    );
  }
}

class _FiltersPill extends StatelessWidget {
  const _FiltersPill({super.key, required this.count, required this.onTap});

  final int count;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final radius = BorderRadius.circular(UmbraRadii.full);
    final active = count > 0;

    return Semantics(
      button: true,
      label: active
          ? l10n.activityFiltersPillCount(count)
          : l10n.activityFiltersPill,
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
                  color: active ? colors.dusk100 : colors.surface,
                  borderRadius: radius,
                  border: Border.all(
                    color: active ? colors.dusk300 : colors.border,
                  ),
                ),
                child: Padding(
                  padding: EdgeInsets.symmetric(horizontal: spacing.space3),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        Icons.tune,
                        size: sizing.iconSm,
                        color: active ? colors.dusk700 : colors.textSecondary,
                      ),
                      SizedBox(width: spacing.space2),
                      Text(
                        active
                            ? l10n.activityFiltersPillCount(count)
                            : l10n.activityFiltersPill,
                        style: type.label.copyWith(
                          color: active ? colors.dusk700 : colors.textSecondary,
                        ),
                      ),
                    ],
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

class _AppliedFilterChip extends StatelessWidget {
  const _AppliedFilterChip({
    super.key,
    required this.label,
    required this.removeLabel,
    required this.onRemove,
  });

  final String label;
  final String removeLabel;
  final VoidCallback onRemove;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final radius = BorderRadius.circular(UmbraRadii.full);

    return Semantics(
      button: true,
      label: removeLabel,
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onRemove,
            borderRadius: radius,
            focusColor: colors.dusk100,
            child: ConstrainedBox(
              constraints: BoxConstraints(minHeight: sizing.buttonHeight),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  color: colors.surface,
                  borderRadius: radius,
                  border: Border.all(color: colors.border),
                ),
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: spacing.space3,
                    vertical: spacing.space1,
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        label,
                        style: type.label.copyWith(color: colors.textSecondary),
                      ),
                      SizedBox(width: spacing.space2),
                      Icon(
                        Icons.close,
                        size: sizing.iconSm,
                        color: colors.textSecondary,
                      ),
                    ],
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

class _ClearAction extends StatelessWidget {
  const _ClearAction({super.key, required this.onTap});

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
      label: l10n.activityFiltersClear,
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: BorderRadius.circular(UmbraRadii.full),
            focusColor: colors.dusk100,
            child: ConstrainedBox(
              constraints: BoxConstraints(minHeight: sizing.buttonHeight),
              child: Padding(
                padding: EdgeInsets.symmetric(horizontal: spacing.space3),
                child: Center(
                  widthFactor: 1,
                  child: Text(
                    l10n.activityFiltersClear,
                    style: type.label.copyWith(color: colors.dusk700),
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
