import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../../home/presentation/home_format.dart';
import '../../data/activity_models.dart';

/// The quiet status and category filters above the Screen 15 log.
///
/// They sit below the app bar and never take the first view from the most
/// recent action. The selected pill uses the single dusk tint; every other pill
/// stays on the paper. Each row is a labelled group for screen readers.
class ActionLogFilters extends StatelessWidget {
  const ActionLogFilters({
    super.key,
    required this.status,
    required this.category,
    required this.onStatus,
    required this.onCategory,
  });

  final ActionStatusFilter status;
  final ActionCategoryFilter category;
  final ValueChanged<ActionStatusFilter> onStatus;
  final ValueChanged<ActionCategoryFilter> onCategory;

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
  const _FilterGroup({required this.label, required this.children});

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
          Text(label, style: type.caption.copyWith(color: colors.textSecondary)),
          SizedBox(height: spacing.space1),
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
                        color: selected
                            ? colors.dusk700
                            : colors.textSecondary,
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
