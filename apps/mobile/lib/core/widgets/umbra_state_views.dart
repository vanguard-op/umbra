import 'package:flutter/material.dart';

import '../../theme/generated/umbra_tokens.dart';
import '../../app/theme/umbra_theme.dart';

/// A declared empty state: headline, supporting line, and an action.
///
/// Feature screens supply the copy from `lib/l10n/`; the widget owns the
/// composition and the token values.
class UmbraEmptyState extends StatelessWidget {
  const UmbraEmptyState({
    super.key,
    required this.headline,
    this.body,
    this.actionLabel,
    this.onAction,
    this.icon,
    this.compact = false,
  });

  final String headline;
  final String? body;
  final String? actionLabel;
  final VoidCallback? onAction;
  final IconData? icon;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final type = tokens.typography;
    final space = tokens.spacing;

    return Center(
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: space.space8 * 8),
        child: Padding(
          padding: EdgeInsets.symmetric(
            horizontal: space.space5,
            vertical: compact ? space.space4 : space.space7,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (icon != null) ...[
                Icon(icon, size: tokens.sizing.iconLg, color: colors.dusk500),
                SizedBox(height: space.space4),
              ],
              Semantics(
                header: true,
                child: Text(
                  headline,
                  textAlign: TextAlign.center,
                  style: type.heading2.copyWith(color: colors.textPrimary),
                ),
              ),
              if (body != null) ...[
                SizedBox(height: space.space2),
                Text(
                  body!,
                  textAlign: TextAlign.center,
                  style: type.body.copyWith(color: colors.textSecondary),
                ),
              ],
              if (actionLabel != null && onAction != null) ...[
                SizedBox(height: space.space5),
                FilledButton(onPressed: onAction, child: Text(actionLabel!)),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

/// An inline error that leaves the rest of the screen usable (global flow:
/// error). [message] is already localized by the caller.
class UmbraInlineError extends StatelessWidget {
  const UmbraInlineError({
    super.key,
    required this.message,
    required this.retryLabel,
    required this.onRetry,
  });

  final String message;
  final String retryLabel;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final type = tokens.typography;
    final space = tokens.spacing;
    final inset = space.space4;

    return Semantics(
      liveRegion: true,
      child: Container(
        padding: EdgeInsets.all(inset),
        decoration: BoxDecoration(
          color: colors.crimson100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          border: Border.all(color: colors.crimson300),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              Icons.error_outline,
              size: tokens.sizing.iconMd,
              color: colors.crimson700,
            ),
            SizedBox(width: space.space3),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    message,
                    style: type.body.copyWith(color: colors.crimson900),
                  ),
                  SizedBox(height: space.space2),
                  TextButton(
                    onPressed: onRetry,
                    style: TextButton.styleFrom(
                      foregroundColor: colors.crimson700,
                      padding: EdgeInsets.symmetric(
                        horizontal: space.space2,
                        vertical: space.space1,
                      ),
                      minimumSize: Size(0, tokens.sizing.buttonHeight),
                    ),
                    child: Text(retryLabel),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Cached content shown while offline with the queued notice.
class UmbraOfflineNotice extends StatelessWidget {
  const UmbraOfflineNotice({super.key, required this.message});

  final String message;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final type = tokens.typography;
    final space = tokens.spacing;

    return Semantics(
      liveRegion: true,
      child: Container(
        width: double.infinity,
        padding: EdgeInsets.symmetric(
          horizontal: space.space4,
          vertical: space.space3,
        ),
        decoration: BoxDecoration(
          color: colors.amber100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
        ),
        child: Row(
          children: [
            Icon(
              Icons.cloud_off_outlined,
              size: tokens.sizing.iconMd,
              color: colors.amber900,
            ),
            SizedBox(width: space.space3),
            Expanded(
              child: Text(
                message,
                style: type.caption.copyWith(color: colors.amber900),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// A queued write that has not reached the API yet.
class UmbraPendingBadge extends StatelessWidget {
  const UmbraPendingBadge({super.key, required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final type = tokens.typography;
    final space = tokens.spacing;

    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: space.space2,
        vertical: space.space1,
      ),
      decoration: BoxDecoration(
        color: colors.amber100,
        borderRadius: BorderRadius.circular(UmbraRadii.full),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(
            Icons.schedule,
            size: tokens.sizing.iconSm,
            color: colors.amber900,
          ),
          SizedBox(width: space.space1),
          Text(label, style: type.caption.copyWith(color: colors.amber900)),
        ],
      ),
    );
  }
}

enum UmbraBadgeTone { neutral, accent, success, warning, danger }

/// A status badge that pairs colour with a label so colour never carries
/// meaning alone (NFR-030).
class UmbraStatusBadge extends StatelessWidget {
  const UmbraStatusBadge({
    super.key,
    required this.label,
    this.tone = UmbraBadgeTone.neutral,
  });

  final String label;
  final UmbraBadgeTone tone;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final type = tokens.typography;
    final space = tokens.spacing;

    final (background, foreground) = switch (tone) {
      UmbraBadgeTone.neutral => (colors.surfaceSecondary, colors.textSecondary),
      UmbraBadgeTone.accent => (colors.dusk100, colors.dusk700),
      UmbraBadgeTone.success => (colors.sage100, colors.sage700),
      UmbraBadgeTone.warning => (colors.amber100, colors.amber700),
      UmbraBadgeTone.danger => (colors.crimson100, colors.crimson700),
    };

    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: space.space2,
        vertical: space.space1,
      ),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(UmbraRadii.full),
      ),
      child: Text(label, style: type.caption.copyWith(color: foreground)),
    );
  }
}

/// A skeleton block sized by the caller from the token scale.
class UmbraSkeletonBox extends StatelessWidget {
  const UmbraSkeletonBox({
    super.key,
    required this.height,
    this.width,
    this.radius = UmbraRadii.md,
  });

  final double height;
  final double? width;
  final double radius;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbra.colors;
    return Container(
      width: width,
      height: height,
      decoration: BoxDecoration(
        color: colors.surfaceSecondary,
        borderRadius: BorderRadius.circular(radius),
      ),
    );
  }
}

/// A loading view shaped like a list of rows, announced once to assistive
/// technology instead of reading every skeleton.
class UmbraListSkeleton extends StatelessWidget {
  const UmbraListSkeleton({super.key, required this.label, this.rows = 4});

  final String label;
  final int rows;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final space = tokens.spacing;
    final inset = space.space4;

    return Semantics(
      label: label,
      child: Padding(
        padding: EdgeInsets.all(inset),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            for (var index = 0; index < rows; index++) ...[
              Row(
                children: [
                  const UmbraSkeletonBox(
                    height: UmbraRadii.lg * 2,
                    width: UmbraRadii.lg * 2,
                  ),
                  SizedBox(width: space.space4),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        UmbraSkeletonBox(height: space.space3),
                        SizedBox(height: space.space2),
                        FractionallySizedBox(
                          widthFactor: 0.6,
                          child: UmbraSkeletonBox(height: space.space3),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              SizedBox(height: space.space4),
            ],
          ],
        ),
      ),
    );
  }
}
