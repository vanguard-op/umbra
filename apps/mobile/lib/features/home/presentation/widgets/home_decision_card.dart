import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/home_models.dart';
import '../home_format.dart';
import 'flexible_badge.dart';

/// The one card that needs a decision (Screen 6 Visual Focus).
///
/// It takes the page's largest type and the only primary action on Home. The
/// other sections stay quiet text and rows beneath it.
class HomeDecisionCard extends StatelessWidget {
  const HomeDecisionCard({
    super.key,
    required this.item,
    required this.pendingCount,
    required this.now,
    required this.onOpen,
  });

  final ApprovalListItem item;
  final int pendingCount;
  final DateTime now;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    final l10n = AppLocalizations.of(context);
    final action = item.action;
    final expires = relativeFuture(l10n, item.approval.expiresAt, now);

    return Semantics(
      container: true,
      label: l10n.homeDecisionLabel,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: colors.surfaceSecondary,
          borderRadius: BorderRadius.circular(UmbraRadii.lg),
          boxShadow: context.umbra.shadows.shadow1,
        ),
        child: Padding(
          padding: EdgeInsets.all(spacing.space5),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Wrap(
                spacing: spacing.space2,
                runSpacing: spacing.space1,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  FlexibleBadge(
                    label: l10n.homeDecisionLabel,
                    tone: UmbraBadgeTone.info,
                    icon: Icons.gavel_outlined,
                  ),
                  Text(
                    l10n.homeDecisionExpires(expires),
                    style: type.caption.copyWith(color: colors.textSecondary),
                  ),
                ],
              ),
              SizedBox(height: spacing.space4),
              Text(
                action.description,
                style: type.heading1.copyWith(color: colors.textPrimary),
              ),
              SizedBox(height: spacing.space3),
              Wrap(
                spacing: spacing.space2,
                runSpacing: spacing.space2,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  FlexibleBadge(
                    label: actionCategoryLabel(l10n, action.category),
                  ),
                  Text(
                    costLabel(l10n, action.costCents),
                    style: type.label.copyWith(color: colors.textSecondary),
                  ),
                ],
              ),
              SizedBox(height: spacing.space3),
              Text(
                l10n.homeDecisionDetail,
                style: type.body.copyWith(color: colors.textSecondary),
              ),
              SizedBox(height: spacing.space5),
              UmbraButton(
                label: l10n.homeReviewApprovals(pendingCount),
                onPressed: onOpen,
                icon: Icons.arrow_forward_outlined,
                expand: true,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
