import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/thread_models.dart';
import '../thread_format.dart';
import '../../../home/presentation/widgets/flexible_badge.dart';

/// A thread the owner's shadow opened from a confirmed proposal, shown inside
/// the owner-shadow conversation (Screen 8 Spawned thread card; FEAT-004).
///
/// It names the friend, the thread's status, and when it last moved, and opens
/// the friend thread. The card never carries the friend's message text; the
/// thread screen owns that.
class ThreadSpawnedCard extends StatelessWidget {
  const ThreadSpawnedCard({
    super.key,
    required this.card,
    required this.now,
    required this.onOpen,
  });

  final ThreadProposalCardEntity card;
  final DateTime now;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final thread = card.thread;
    if (thread == null) {
      return const SizedBox.shrink();
    }
    final statusLabel = switch (thread.status) {
      'paused' => l10n.threadSpawnedPaused,
      'closed' => l10n.threadSpawnedClosed,
      _ => l10n.threadSpawnedActive,
    };
    final tone = switch (thread.status) {
      'paused' => UmbraBadgeTone.warning,
      'closed' => UmbraBadgeTone.neutral,
      _ => UmbraBadgeTone.success,
    };
    final timestamp = relativePast(l10n, thread.lastMessageAt, now);

    return Semantics(
      container: true,
      button: true,
      label: [
        l10n.threadSpawnedTitle,
        card.recipient.displayName,
        statusLabel,
        l10n.threadSpawnedLastReply(timestamp),
        l10n.threadSpawnedOpen,
      ].join('. '),
      child: ExcludeSemantics(
        child: UmbraSurface(
          tone: UmbraSurfaceTone.secondary,
          padding: EdgeInsets.all(spacing.space4),
          onTap: onOpen,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(
                    Icons.auto_awesome_outlined,
                    size: context.umbraSize.iconMd,
                    color: colors.dusk700,
                  ),
                  SizedBox(width: spacing.space2),
                  Expanded(
                    child: Text(
                      l10n.threadSpawnedTitle,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.label.copyWith(color: colors.textSecondary),
                    ),
                  ),
                  Icon(
                    Icons.chevron_right,
                    size: context.umbraSize.iconMd,
                    color: colors.textSecondary,
                  ),
                ],
              ),
              SizedBox(height: spacing.space2),
              Text(
                card.recipient.displayName,
                style: type.bodyLg.copyWith(color: colors.textPrimary),
              ),
              SizedBox(height: spacing.space2),
              Wrap(
                spacing: spacing.space2,
                runSpacing: spacing.space1,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  FlexibleBadge(label: statusLabel, tone: tone),
                  Text(
                    l10n.threadSpawnedLastReply(timestamp),
                    style: type.caption.copyWith(color: colors.textSecondary),
                  ),
                ],
              ),
              SizedBox(height: spacing.space2),
              Align(
                alignment: Alignment.centerLeft,
                child: Text(
                  l10n.threadSpawnedOpen,
                  style: type.label.copyWith(color: colors.dusk700),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// A pending approval carried by a spawned thread, surfaced in the
/// owner-shadow conversation (Screen 8 Approval card; FEAT-004).
///
/// It shows the action, its category, cost, and expiry, and opens the friend
/// thread with the approval sheet in view. It is rendered only while the
/// approval is pending and before its expiry.
class ThreadSpawnedApprovalCard extends StatelessWidget {
  const ThreadSpawnedApprovalCard({
    super.key,
    required this.item,
    required this.now,
    required this.onOpen,
  });

  final ThreadApprovalListItem item;
  final DateTime now;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final action = item.action;

    return Semantics(
      container: true,
      button: true,
      label: l10n.threadSpawnedApprovalTitle,
      child: ExcludeSemantics(
        child: UmbraSurface(
          tone: UmbraSurfaceTone.secondary,
          border: true,
          padding: EdgeInsets.all(spacing.space4),
          onTap: onOpen,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Icon(
                    Icons.gavel_outlined,
                    size: context.umbraSize.iconMd,
                    color: colors.dusk700,
                  ),
                  SizedBox(width: spacing.space2),
                  Expanded(
                    child: Text(
                      l10n.threadSpawnedApprovalTitle,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.label.copyWith(color: colors.dusk700),
                    ),
                  ),
                ],
              ),
              SizedBox(height: spacing.space3),
              Text(
                action.description,
                maxLines: 3,
                overflow: TextOverflow.ellipsis,
                style: type.bodyLg.copyWith(color: colors.textPrimary),
              ),
              SizedBox(height: spacing.space2),
              Wrap(
                spacing: spacing.space2,
                runSpacing: spacing.space1,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  FlexibleBadge(
                    label: actionCategoryLabel(l10n, action.category),
                  ),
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
              SizedBox(height: spacing.space3),
              Align(
                alignment: Alignment.centerLeft,
                child: UmbraButton(
                  label: l10n.threadSpawnedApprovalReview,
                  variant: UmbraButtonVariant.secondary,
                  onPressed: onOpen,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
