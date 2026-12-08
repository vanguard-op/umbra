import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/thread_models.dart';
import '../../data/thread_selection.dart';
import '../../../home/presentation/widgets/flexible_badge.dart';
import '../thread_format.dart';

/// A titled state banner (paused, consent ended, offline, takeover).
class ThreadBanner extends StatelessWidget {
  const ThreadBanner({
    super.key,
    required this.title,
    required this.body,
    this.tone = UmbraNoticeTone.info,
    this.icon,
    this.detail,
    this.actionLabel,
    this.onAction,
    this.liveRegion = false,
  });

  final String title;
  final String body;
  final UmbraNoticeTone tone;
  final IconData? icon;
  final String? detail;
  final String? actionLabel;
  final VoidCallback? onAction;
  final bool liveRegion;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final sizing = context.umbraSize;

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
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: type.label.copyWith(color: foreground)),
                    SizedBox(height: spacing.space1),
                    Text(
                      body,
                      style: type.body.copyWith(color: colors.textPrimary),
                    ),
                    if (detail != null) ...[
                      SizedBox(height: spacing.space1),
                      Text(
                        detail!,
                        style: type.caption.copyWith(
                          color: colors.textSecondary,
                        ),
                      ),
                    ],
                    if (actionLabel != null && onAction != null) ...[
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

/// The self-harm crisis resources (Screen 8 Crisis resources).
class ThreadCrisisNotice extends StatelessWidget {
  const ThreadCrisisNotice({
    super.key,
    required this.onOpenLink,
    required this.linkFailed,
  });

  final VoidCallback onOpenLink;
  final bool linkFailed;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      liveRegion: true,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: colors.crimson100,
          borderRadius: BorderRadius.circular(UmbraRadii.md),
          border: Border.all(color: colors.crimson300),
        ),
        child: Padding(
          padding: EdgeInsets.all(spacing.space4),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                Icons.favorite_border,
                size: sizing.iconMd,
                color: colors.crimson700,
              ),
              SizedBox(width: spacing.space3),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      l10n.threadCrisisTitle,
                      style: type.label.copyWith(color: colors.crimson700),
                    ),
                    SizedBox(height: spacing.space1),
                    Text(
                      l10n.threadCrisisBody,
                      style: type.body.copyWith(color: colors.textPrimary),
                    ),
                    SizedBox(height: spacing.space2),
                    Text(
                      l10n.threadCrisisHotline,
                      style: type.body.copyWith(color: colors.textPrimary),
                    ),
                    if (linkFailed) ...[
                      SizedBox(height: spacing.space2),
                      Text(
                        l10n.threadCrisisLinkFailed,
                        style: type.caption.copyWith(color: colors.crimson700),
                      ),
                    ],
                    TextButton(
                      onPressed: onOpenLink,
                      style: TextButton.styleFrom(
                        foregroundColor: colors.crimson700,
                      ),
                      child: Text(l10n.threadCrisisLink),
                    ),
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

/// The approval prompt that follows the latest agent message (Screen 8
/// Approval bottom sheet exit; FEAT-007).
class ThreadApprovalPrompt extends StatelessWidget {
  const ThreadApprovalPrompt({
    super.key,
    required this.item,
    required this.now,
    required this.onOpen,
    required this.onRequestFresh,
  });

  final ThreadApprovalListItem item;
  final DateTime now;
  final VoidCallback onOpen;
  final VoidCallback onRequestFresh;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final expired = isApprovalExpired(item.approval, now);
    final action = item.action;

    final content = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Icon(
              expired ? Icons.schedule_outlined : Icons.gavel_outlined,
              size: sizing.iconMd,
              color: expired ? colors.clay700 : colors.dusk700,
            ),
            SizedBox(width: spacing.space2),
            Expanded(
              child: Text(
                l10n.threadApprovalTitle,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: type.label.copyWith(
                  color: expired ? colors.clay700 : colors.dusk700,
                ),
              ),
            ),
            Icon(
              Icons.chevron_right,
              size: sizing.iconMd,
              color: colors.textSecondary,
            ),
          ],
        ),
        SizedBox(height: spacing.space3),
        Text(
          expired ? l10n.threadApprovalExpiredTitle : action.description,
          maxLines: 3,
          overflow: TextOverflow.ellipsis,
          style: type.bodyLg.copyWith(color: colors.textPrimary),
        ),
        SizedBox(height: spacing.space2),
        Text(
          expired ? l10n.threadApprovalExpiredBody : l10n.threadApprovalBody,
          style: type.body.copyWith(color: colors.textSecondary),
        ),
        SizedBox(height: spacing.space3),
        Wrap(
          spacing: spacing.space2,
          runSpacing: spacing.space2,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            FlexibleBadge(label: actionCategoryLabel(l10n, action.category)),
            Text(
              costLabel(l10n, action.costCents),
              style: type.label.copyWith(color: colors.textSecondary),
            ),
            Text(
              l10n.threadApprovalExpires,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
            Text(
              relativeFuture(l10n, item.approval.expiresAt, now),
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ],
        ),
        if (expired) ...[
          SizedBox(height: spacing.space3),
          UmbraButton(
            label: l10n.threadApprovalRequestFresh,
            onPressed: onRequestFresh,
            variant: UmbraButtonVariant.secondary,
          ),
        ],
      ],
    );

    final card = expired
        ? UmbraSurface(
            tone: UmbraSurfaceTone.secondary,
            border: true,
            padding: EdgeInsets.all(spacing.space4),
            child: content,
          )
        : Semantics(
            button: true,
            label: l10n.threadApprovalTitle,
            child: UmbraSurface(
              tone: UmbraSurfaceTone.secondary,
              border: true,
              padding: EdgeInsets.all(spacing.space4),
              onTap: onOpen,
              child: content,
            ),
          );

    // The accent ties the decision to the message that produced it, so it
    // reads as the next step in the timeline rather than a detached card.
    return Container(
      decoration: BoxDecoration(
        border: Border(
          left: BorderSide(
            color: expired ? colors.clay500 : colors.dusk700,
            width: context.umbra.focus.width,
          ),
        ),
      ),
      padding: EdgeInsets.only(left: spacing.space3),
      child: card,
    );
  }
}
