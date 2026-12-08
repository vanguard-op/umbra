import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// A token-bound single-choice pill used by the notification channels
/// (Screen 18).
///
/// The selected fill, border, text, and radius come from the theme; a disabled
/// pill stays readable at the muted text shade.
class SettingsChoicePill extends StatelessWidget {
  const SettingsChoicePill({
    super.key,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final bool selected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final radius = BorderRadius.circular(UmbraRadii.full);
    final enabled = onTap != null;

    return Semantics(
      button: true,
      selected: selected,
      enabled: enabled,
      label: label,
      child: ExcludeSemantics(
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onTap,
            borderRadius: radius,
            focusColor: colors.dusk100,
            child: ConstrainedBox(
              constraints: BoxConstraints(
                minWidth: sizing.buttonHeight,
                minHeight: sizing.buttonHeight,
              ),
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
                    horizontal: spacing.space2,
                    vertical: spacing.space2,
                  ),
                  child: Center(
                    widthFactor: 1,
                    child: Text(
                      label,
                      style: type.label.copyWith(
                        color: !enabled
                            ? colors.ink300
                            : selected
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
