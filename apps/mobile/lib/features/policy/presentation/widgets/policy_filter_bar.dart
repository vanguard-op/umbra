import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/policy_format.dart';
import '../policy_labels.dart';

/// The quiet category filter above the Screen 12 rule list.
///
/// The selected pill uses the single dusk tint; every other pill stays on the
/// paper so the default card keeps the first view.
class PolicyFilterBar extends StatelessWidget {
  const PolicyFilterBar({
    super.key,
    required this.selected,
    required this.onSelected,
  });

  /// Null means every category.
  final String? selected;
  final ValueChanged<String?> onSelected;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Semantics(
      container: true,
      label: l10n.policyFilterLabel,
      child: Wrap(
        spacing: context.umbraSpace.space2,
        runSpacing: context.umbraSpace.space2,
        children: [
          _FilterPill(
            label: l10n.policyFilterAll,
            selected: selected == null,
            onTap: () => onSelected(null),
          ),
          for (final category in policyCategories)
            _FilterPill(
              label: policyCategoryLabel(l10n, category),
              selected: selected == category,
              onTap: () => onSelected(category),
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
                    horizontal: spacing.space4,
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
