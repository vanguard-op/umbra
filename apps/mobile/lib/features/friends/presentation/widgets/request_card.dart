import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import 'friend_rows.dart';

/// One pending friendship shown as a quiet supporting card (Screen 10).
///
/// The consent choice, not this card, owns the screen; the card only names the
/// person and why they are here. The status badge sits inside the text column
/// and lets its label ellipsize so a narrow card never clips.
class RequestCard extends StatelessWidget {
  const RequestCard({
    super.key,
    required this.name,
    required this.headline,
    required this.body,
    required this.badgeLabel,
    this.badgeTone = UmbraBadgeTone.info,
    this.badgeIcon,
    this.detailsLabel,
    this.onDetails,
  });

  final String name;
  final String headline;
  final String body;
  final String badgeLabel;
  final UmbraBadgeTone badgeTone;
  final IconData? badgeIcon;
  final String? detailsLabel;
  final VoidCallback? onDetails;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final showDetails = detailsLabel != null && onDetails != null;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      padding: EdgeInsets.all(spacing.space4),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              InitialsAvatar(name: name),
              SizedBox(width: spacing.space3),
              Expanded(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      headline,
                      style: type.bodyLg.copyWith(color: colors.textPrimary),
                    ),
                    SizedBox(height: spacing.space1),
                    Text(
                      body,
                      style: type.body.copyWith(color: colors.textSecondary),
                    ),
                    SizedBox(height: spacing.space3),
                    _RequestStatusBadge(
                      label: badgeLabel,
                      tone: badgeTone,
                      icon: badgeIcon,
                    ),
                  ],
                ),
              ),
            ],
          ),
          if (showDetails) ...[
            SizedBox(height: spacing.space2),
            Align(
              alignment: Alignment.centerLeft,
              child: UmbraButton(
                label: detailsLabel!,
                variant: UmbraButtonVariant.ghost,
                icon: Icons.info_outline,
                onPressed: onDetails,
              ),
            ),
          ],
        ],
      ),
    );
  }
}

/// The kit badge with a flexible label, so a narrow request card can ellipsize
/// a long status without clipping.
class _RequestStatusBadge extends StatelessWidget {
  const _RequestStatusBadge({
    required this.label,
    required this.tone,
    this.icon,
  });

  final String label;
  final UmbraBadgeTone tone;
  final IconData? icon;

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
                maxLines: 1,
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
