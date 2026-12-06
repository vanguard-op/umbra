import 'package:flutter/material.dart';

import '../../app/theme/umbra_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../theme/generated/umbra_tokens.dart';
import 'umbra_button.dart';
import 'umbra_skeleton.dart';
import 'umbra_surface.dart';

/// A calm empty state: one illustration or glyph, a headline, a supporting
/// line, and at most one primary action.
class UmbraEmptyState extends StatelessWidget {
  const UmbraEmptyState({
    super.key,
    required this.icon,
    required this.headline,
    required this.body,
    this.actionLabel,
    this.onAction,
    this.illustration,
    this.compact = false,
  });

  final IconData icon;
  final String headline;
  final String body;
  final String? actionLabel;
  final VoidCallback? onAction;
  final Widget? illustration;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final showAction = actionLabel != null && onAction != null;

    return Center(
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: spacing.space5,
          vertical: spacing.space6,
        ),
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: spacing.space8 * 6),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              if (illustration != null)
                illustration!
              else
                Container(
                  width: sizing.iconLg * 3,
                  height: sizing.iconLg * 3,
                  decoration: BoxDecoration(
                    color: colors.dusk100,
                    shape: BoxShape.circle,
                  ),
                  child: Icon(icon, size: sizing.iconLg, color: colors.dusk700),
                ),
              SizedBox(height: compact ? spacing.space4 : spacing.space5),
              Text(
                headline,
                textAlign: TextAlign.center,
                style: type.heading1.copyWith(color: colors.textPrimary),
              ),
              SizedBox(height: spacing.space2),
              Text(
                body,
                textAlign: TextAlign.center,
                style: type.body.copyWith(color: colors.textSecondary),
              ),
              if (showAction) ...[
                SizedBox(height: spacing.space5),
                UmbraButton(
                  label: actionLabel!,
                  onPressed: onAction,
                  variant: UmbraButtonVariant.primary,
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

/// An inline error that leaves the rest of the screen usable.
///
/// The retry action is secondary so the failed section does not dominate a
/// screen whose healthy sections still work; support stays a ghost link.
class UmbraErrorState extends StatelessWidget {
  const UmbraErrorState({
    super.key,
    required this.headline,
    required this.body,
    this.retryLabel,
    this.onRetry,
    this.supportLabel,
    this.onSupport,
  });

  final String headline;
  final String body;
  final String? retryLabel;
  final VoidCallback? onRetry;
  final String? supportLabel;
  final VoidCallback? onSupport;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    return UmbraSurface(
      tone: UmbraSurfaceTone.secondary,
      border: true,
      padding: EdgeInsets.all(spacing.space4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            Icons.error_outline,
            size: sizing.iconLg,
            color: colors.crimson500,
          ),
          SizedBox(width: spacing.space3),
          Expanded(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  headline,
                  style: type.heading2.copyWith(color: colors.textPrimary),
                ),
                SizedBox(height: spacing.space1),
                Text(
                  body,
                  style: type.body.copyWith(color: colors.textSecondary),
                ),
                if (onRetry != null || onSupport != null) ...[
                  SizedBox(height: spacing.space3),
                  Wrap(
                    spacing: spacing.space2,
                    runSpacing: spacing.space2,
                    children: [
                      if (onRetry != null)
                        UmbraButton(
                          label: retryLabel ?? l10n.retryLabel,
                          onPressed: onRetry,
                          variant: UmbraButtonVariant.secondary,
                        ),
                      if (onSupport != null)
                        UmbraButton(
                          label: supportLabel ?? l10n.supportLinkLabel,
                          onPressed: onSupport,
                          variant: UmbraButtonVariant.ghost,
                        ),
                    ],
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Loading skeletons shaped like the final list layout.
class UmbraLoadingState extends StatelessWidget {
  const UmbraLoadingState({super.key, this.label, this.rows = 4});

  final String? label;
  final int rows;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      label: label ?? l10n.loadingLabel,
      child: ExcludeSemantics(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (var index = 0; index < rows; index++) ...[
              if (index > 0) SizedBox(height: spacing.space4),
              Row(
                children: [
                  UmbraSkeleton(
                    width: sizing.buttonHeight,
                    height: sizing.buttonHeight,
                    borderRadius: UmbraRadii.md,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        UmbraSkeleton(height: spacing.space3),
                        SizedBox(height: spacing.space2),
                        FractionallySizedBox(
                          widthFactor: 0.6,
                          alignment: Alignment.centerLeft,
                          child: UmbraSkeleton(height: spacing.space2),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// The tones an inline notice can carry.
enum UmbraNoticeTone { neutral, info, success, warning, danger }

/// A quiet inline notice for offline, queued, and confirmation messages.
///
/// The tint and border come from the status family, and the message text stays
/// in the family's readable shade. Set [liveRegion] when the notice arrives
/// while the user is already on the screen.
class UmbraInlineNotice extends StatelessWidget {
  const UmbraInlineNotice({
    super.key,
    required this.message,
    this.tone = UmbraNoticeTone.info,
    this.icon,
    this.actionLabel,
    this.onAction,
    this.liveRegion = false,
  });

  final String message;
  final UmbraNoticeTone tone;
  final IconData? icon;
  final String? actionLabel;
  final VoidCallback? onAction;
  final bool liveRegion;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final (background, border, foreground, defaultIcon) = switch (tone) {
      UmbraNoticeTone.neutral => (
        colors.ink200,
        colors.ink300,
        colors.ink900,
        Icons.info_outline,
      ),
      UmbraNoticeTone.info => (
        colors.dusk100,
        colors.dusk300,
        colors.dusk700,
        Icons.info_outline,
      ),
      UmbraNoticeTone.success => (
        colors.sage100,
        colors.sage300,
        colors.sage700,
        Icons.check_circle_outline,
      ),
      UmbraNoticeTone.warning => (
        colors.clay100,
        colors.clay300,
        colors.clay700,
        Icons.warning_amber_rounded,
      ),
      UmbraNoticeTone.danger => (
        colors.crimson100,
        colors.crimson300,
        colors.crimson700,
        Icons.error_outline,
      ),
    };

    final showAction = actionLabel != null && onAction != null;

    return Semantics(
      container: true,
      liveRegion: liveRegion,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: background,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          border: Border.all(color: border),
        ),
        child: Padding(
          padding: EdgeInsets.all(spacing.space4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(icon ?? defaultIcon, size: sizing.iconMd, color: foreground),
              SizedBox(width: spacing.space3),
              Expanded(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(message, style: type.body.copyWith(color: foreground)),
                    if (showAction) ...[
                      SizedBox(height: spacing.space2),
                      TextButton(
                        onPressed: onAction,
                        style: TextButton.styleFrom(
                          foregroundColor: foreground,
                        ),
                        child: Text(actionLabel!),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
