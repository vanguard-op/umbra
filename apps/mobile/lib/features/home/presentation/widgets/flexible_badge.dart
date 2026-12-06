import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// A compact status label that can wrap inside a narrow card at large text
/// scales.
///
/// The kit's [UmbraBadge] keeps a single-line intrinsic row; this variant lets
/// the label take a second line instead of overflowing when the system text
/// scale grows (branding.md Accessibility). The tone pairs its tint with text
/// and an optional glyph, so colour never carries the meaning alone.
class FlexibleBadge extends StatelessWidget {
  const FlexibleBadge({
    super.key,
    required this.label,
    this.tone = UmbraBadgeTone.neutral,
    this.icon,
    this.maxLines = 2,
  });

  final String label;
  final UmbraBadgeTone tone;
  final IconData? icon;
  final int maxLines;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final (background, foreground) = switch (tone) {
      UmbraBadgeTone.neutral => (colors.ink200, colors.ink700),
      UmbraBadgeTone.info => (colors.dusk100, colors.dusk700),
      UmbraBadgeTone.success => (colors.sage100, colors.sage700),
      UmbraBadgeTone.warning => (colors.clay100, colors.clay700),
      UmbraBadgeTone.danger => (colors.crimson100, colors.crimson700),
    };

    return DecoratedBox(
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(UmbraRadii.sm),
      ),
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: spacing.space2,
          vertical: spacing.space1,
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (icon != null) ...[
              Icon(icon, size: sizing.iconSm, color: foreground),
              SizedBox(width: spacing.space1),
            ],
            Flexible(
              child: Text(
                label,
                maxLines: maxLines,
                overflow: TextOverflow.ellipsis,
                style: type.caption.copyWith(color: foreground),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
