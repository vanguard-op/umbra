import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/activity_models.dart';
import '../activity_format.dart';

/// The Screen 15 filter sheet (FEAT-008, Screen 15).
///
/// Status, Category, and Date live in three labelled sections. Every choice is
/// drafted here and applied only when the owner taps Apply, so a dismissed
/// sheet leaves the log untouched; Clear all returns the unfiltered selection.
class ActionLogFilterSheet extends StatefulWidget {
  const ActionLogFilterSheet({
    super.key,
    required this.initial,
    required this.now,
  });

  /// The selection the log currently applies.
  final ActionFilterSelection initial;

  /// The clock the date presets count from.
  final DateTime now;

  /// Shows the sheet and returns the selection to apply, or null on dismiss.
  static Future<ActionFilterSelection?> show(
    BuildContext context, {
    required ActionFilterSelection initial,
    required DateTime now,
  }) {
    return showModalBottomSheet<ActionFilterSelection>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      showDragHandle: true,
      builder: (context) => SingleChildScrollView(
        child: ActionLogFilterSheet(initial: initial, now: now),
      ),
    );
  }

  @override
  State<ActionLogFilterSheet> createState() => _ActionLogFilterSheetState();
}

class _ActionLogFilterSheetState extends State<ActionLogFilterSheet> {
  late ActionFilterSelection _draft;

  @override
  void initState() {
    super.initState();
    _draft = widget.initial;
  }

  void _selectStatus(ActionStatusFilter status) {
    setState(() => _draft = _draft.copyWith(status: status));
  }

  void _selectCategory(ActionCategoryFilter category) {
    setState(() => _draft = _draft.copyWith(category: category));
  }

  void _selectDateRange(ActionDateRange range) {
    setState(() => _draft = _draft.copyWith(dateRange: range));
  }

  Future<void> _pickCustomRange() async {
    final l10n = AppLocalizations.of(context);
    final now = widget.now.toLocal();
    final firstDate = DateTime(now.year - 5);
    final lastDate = DateTime(now.year, now.month, now.day);
    final current = _draft.dateRange;
    final currentStart = _clampDay(
      current.start?.toLocal(),
      firstDate,
      lastDate,
    );
    final currentEnd = _clampDay(current.end?.toLocal(), firstDate, lastDate);
    final picked = await showDateRangePicker(
      context: context,
      currentDate: now,
      firstDate: firstDate,
      lastDate: lastDate,
      initialDateRange: DateTimeRange(start: currentStart, end: currentEnd),
      initialEntryMode: DatePickerEntryMode.calendarOnly,
      helpText: l10n.activityFilterDatePickerTitle,
      saveText: l10n.activityFilterDatePickerApply,
      cancelText: l10n.activityFilterDatePickerCancel,
    );
    if (!mounted || picked == null) {
      return;
    }
    _selectDateRange(ActionDateRange.custom(picked.start, picked.end));
  }

  DateTime _clampDay(DateTime? day, DateTime first, DateTime last) {
    final candidate = day ?? last;
    if (candidate.isBefore(first)) {
      return first;
    }
    if (candidate.isAfter(last)) {
      return last;
    }
    return candidate;
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return UmbraSheet(
      title: l10n.activityFiltersSheetTitle,
      actions: [
        UmbraButton(
          key: const ValueKey('activity-filter-clear-all'),
          label: l10n.activityFiltersClearAll,
          variant: UmbraButtonVariant.ghost,
          onPressed: () =>
              Navigator.of(context).pop(const ActionFilterSelection.all()),
        ),
        UmbraButton(
          key: const ValueKey('activity-filter-apply'),
          label: l10n.activityFiltersApply,
          onPressed: () => Navigator.of(context).pop(_draft),
        ),
      ],
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _FilterSection(
            label: l10n.activityFilterStatusLabel,
            children: [
              for (final status in ActionStatusFilter.values)
                _ChoicePill(
                  key: ValueKey('activity-filter-status-${status.name}'),
                  label: actionStatusFilterLabel(l10n, status),
                  selected: _draft.status == status,
                  onTap: () => _selectStatus(status),
                ),
            ],
          ),
          SizedBox(height: spacing.space5),
          _FilterSection(
            label: l10n.activityFilterCategoryLabel,
            children: [
              for (final category in ActionCategoryFilter.values)
                _ChoicePill(
                  key: ValueKey('activity-filter-category-${category.name}'),
                  label: actionCategoryFilterLabel(l10n, category),
                  selected: _draft.category == category,
                  onTap: () => _selectCategory(category),
                ),
            ],
          ),
          SizedBox(height: spacing.space5),
          _FilterSection(
            label: l10n.activityFilterDateLabel,
            children: [
              _ChoicePill(
                key: const ValueKey('activity-filter-date-today'),
                label: l10n.activityFilterDateToday,
                selected: _draft.dateRange.preset == ActionDatePreset.today,
                onTap: () =>
                    _selectDateRange(ActionDateRange.today(widget.now)),
              ),
              _ChoicePill(
                key: const ValueKey('activity-filter-date-7d'),
                label: l10n.activityFilterDateLast7,
                selected: _draft.dateRange.preset == ActionDatePreset.last7Days,
                onTap: () =>
                    _selectDateRange(ActionDateRange.last7Days(widget.now)),
              ),
              _ChoicePill(
                key: const ValueKey('activity-filter-date-30d'),
                label: l10n.activityFilterDateLast30,
                selected:
                    _draft.dateRange.preset == ActionDatePreset.last30Days,
                onTap: () =>
                    _selectDateRange(ActionDateRange.last30Days(widget.now)),
              ),
              _ChoicePill(
                key: const ValueKey('activity-filter-date-all'),
                label: l10n.activityFilterDateAll,
                selected: _draft.dateRange.preset == ActionDatePreset.allTime,
                onTap: () => _selectDateRange(const ActionDateRange.allTime()),
              ),
              _ChoicePill(
                key: const ValueKey('activity-filter-date-custom'),
                label: _draft.dateRange.preset == ActionDatePreset.custom
                    ? actionDateRangeLabel(l10n, _draft.dateRange)
                    : l10n.activityFilterDateCustom,
                selected: _draft.dateRange.preset == ActionDatePreset.custom,
                onTap: _pickCustomRange,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _FilterSection extends StatelessWidget {
  const _FilterSection({required this.label, required this.children});

  final String label;
  final List<Widget> children;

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
          SizedBox(height: spacing.space2),
          Wrap(
            spacing: spacing.space2,
            runSpacing: spacing.space2,
            children: children,
          ),
        ],
      ),
    );
  }
}

class _ChoicePill extends StatelessWidget {
  const _ChoicePill({
    super.key,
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
                    vertical: spacing.space1,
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
