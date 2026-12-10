import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../data/thread_models.dart';
import '../thread_format.dart';
import '../../../home/presentation/widgets/flexible_badge.dart';

/// A pending approval carried by a thread dispatched from this session,
/// surfaced inline in the owner-shadow conversation (Screen 8 Approval card;
/// FEAT-004).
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
