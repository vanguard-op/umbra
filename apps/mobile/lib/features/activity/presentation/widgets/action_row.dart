import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../../home/presentation/home_format.dart';
import '../../data/activity_models.dart';
import '../activity_format.dart';
import 'action_edited_badge.dart';
import 'action_status_badge.dart';

/// The lead card for the most recent action (Screen 15 Visual Focus).
///
/// The newest status owns the first view: it opens with the status badge and
/// the brightest type on the screen, then the description. The rest of the log
/// recedes into quiet rows beneath it.
class ActionLeadCard extends StatelessWidget {
  const ActionLeadCard({
    super.key,
    required this.record,
    required this.now,
    required this.onOpen,
  });

  final ActivityAction record;
  final DateTime now;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final action = record.action;
    final at = action.executedAt ?? action.createdAt;

    return Semantics(
      container: true,
      button: true,
      label:
          '${l10n.activityLatestLabel}, ${actionStatusLabel(l10n, action.status)}, '
          '${action.description}',
      child: ExcludeSemantics(
        child: UmbraSurface(
          tone: UmbraSurfaceTone.secondary,
          padding: EdgeInsets.all(spacing.space5),
          onTap: onOpen,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Wrap(
                spacing: spacing.space2,
                runSpacing: spacing.space2,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Text(
                    l10n.activityLatestLabel,
                    style: type.caption.copyWith(color: colors.textSecondary),
                  ),
                  ActionStatusBadge(status: action.status),
                  if (record.isEdited) const ActionEditedBadge(isEdited: true),
                ],
              ),
              SizedBox(height: spacing.space3),
              Text(
                action.description,
                maxLines: 3,
                overflow: TextOverflow.ellipsis,
                style: type.heading1.copyWith(color: colors.textPrimary),
              ),
              SizedBox(height: spacing.space3),
              Wrap(
                spacing: spacing.space3,
                runSpacing: spacing.space1,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  _Meta(
                    icon: actionCategoryIcon(action.category),
                    label: actionCategoryLabel(l10n, action.category),
                  ),
                  _Meta(
                    icon: Icons.speed_outlined,
                    label: approvalRiskLabel(l10n, action.riskLevel),
                  ),
                  _Meta(
                    icon: Icons.payments_outlined,
                    label: actionAmountLabel(l10n, record),
                  ),
                  Text(
                    relativePast(l10n, at, now),
                    style: type.caption.copyWith(color: colors.textSecondary),
                  ),
                ],
              ),
              SizedBox(height: spacing.space3),
              Row(
                children: [
                  Icon(
                    Icons.arrow_forward_outlined,
                    size: sizing.iconMd,
                    color: colors.dusk700,
                  ),
                  SizedBox(width: spacing.space2),
                  Flexible(
                    child: Text(
                      l10n.actionDetailTitle,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.label.copyWith(color: colors.dusk700),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// One quieter action row for the rest of the log.
///
/// The description takes two lines before it truncates, and the status and time
/// stay on the row even when the text is longer (Screen 15 Long description).
class ActionLogRow extends StatelessWidget {
  const ActionLogRow({
    super.key,
    required this.record,
    required this.now,
    required this.onOpen,
    this.showDivider = false,
  });

  final ActivityAction record;
  final DateTime now;
  final VoidCallback onOpen;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final action = record.action;
    final at = action.executedAt ?? action.createdAt;
    final radius = BorderRadius.circular(UmbraRadii.md);

    final row = Material(
      type: MaterialType.transparency,
      child: InkWell(
        onTap: onOpen,
        borderRadius: radius,
        focusColor: colors.dusk100,
        child: ConstrainedBox(
          constraints: BoxConstraints(minHeight: sizing.buttonHeight),
          child: Padding(
            padding: EdgeInsets.symmetric(
              horizontal: spacing.space4,
              vertical: spacing.space3,
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: sizing.buttonHeight,
                  height: sizing.buttonHeight,
                  decoration: BoxDecoration(
                    color: colors.surface,
                    borderRadius: radius,
                  ),
                  child: Icon(
                    actionCategoryIcon(action.category),
                    size: sizing.iconMd,
                    color: colors.textSecondary,
                  ),
                ),
                SizedBox(width: spacing.space3),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        action.description,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: type.bodyLg.copyWith(color: colors.textPrimary),
                      ),
                      SizedBox(height: spacing.space1),
                      Wrap(
                        spacing: spacing.space2,
                        runSpacing: spacing.space1,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          ActionStatusBadge(status: action.status),
                          if (record.isEdited)
                            const ActionEditedBadge(isEdited: true),
                          Text(
                            actionCategoryLabel(l10n, action.category),
                            style: type.caption.copyWith(
                              color: colors.textSecondary,
                            ),
                          ),
                          Text(
                            relativePast(l10n, at, now),
                            style: type.caption.copyWith(
                              color: colors.textSecondary,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );

    if (!showDivider) {
      return row;
    }
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        row,
        Divider(height: spacing.space1, thickness: 1, color: colors.border),
      ],
    );
  }
}

class _Meta extends StatelessWidget {
  const _Meta({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: sizing.iconSm, color: colors.textSecondary),
        SizedBox(width: spacing.space1),
        Flexible(
          child: Text(
            label,
            style: context.umbraType.caption.copyWith(
              color: colors.textSecondary,
            ),
          ),
        ),
      ],
    );
  }
}
