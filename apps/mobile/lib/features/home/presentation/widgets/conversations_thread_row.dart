import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/home_models.dart';
import '../home_format.dart';
import 'flexible_badge.dart';

/// One conversation row (Screen 7).
///
/// The row waiting on the owner carries the accent and a label, so the next
/// action is visible before the name; every other row stays quiet.
class ConversationsThreadRow extends StatelessWidget {
  const ConversationsThreadRow({
    super.key,
    required this.item,
    required this.now,
    required this.onOpen,
    this.focused = false,
    this.showDivider = false,
  });

  final ThreadListItem item;
  final DateTime now;
  final VoidCallback onOpen;
  final bool focused;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final l10n = AppLocalizations.of(context);
    final name = threadRowName(l10n, item);
    final preview = threadRowPreview(l10n, item);
    final status = threadRowStatus(l10n, item);
    final timestamp = relativePast(l10n, item.thread.lastMessageAt, now);
    final waiting = item.waitingForOwner;

    final leadingIcon = switch (item.thread.status) {
      _ when waiting => Icons.mark_chat_unread_outlined,
      'paused' => Icons.pause_circle_outline,
      'closed' => Icons.lock_outline,
      _ => Icons.chat_bubble_outline,
    };
    final leadingColor = switch (item.thread.status) {
      _ when waiting => colors.dusk700,
      'paused' => colors.clay700,
      _ => colors.textSecondary,
    };

    final row = Material(
      type: MaterialType.transparency,
      child: InkWell(
        onTap: onOpen,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        child: Container(
          constraints: BoxConstraints(minHeight: sizing.buttonHeight),
          decoration: BoxDecoration(
            color: focused ? colors.surfaceSecondary : colors.surface,
            borderRadius: BorderRadius.circular(UmbraRadii.md),
            border: waiting
                ? Border(
                    left: BorderSide(
                      color: colors.dusk700,
                      width: context.umbra.focus.width,
                    ),
                  )
                : null,
          ),
          padding: EdgeInsets.symmetric(
            horizontal: spacing.space4,
            vertical: spacing.space3,
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Padding(
                padding: EdgeInsets.only(top: spacing.space1),
                child: Icon(
                  leadingIcon,
                  size: sizing.iconMd,
                  color: leadingColor,
                ),
              ),
              SizedBox(width: spacing.space3),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Text(
                            name,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: (focused ? type.heading2 : type.bodyLg)
                                .copyWith(color: colors.textPrimary),
                          ),
                        ),
                        SizedBox(width: spacing.space2),
                        Flexible(
                          child: Text(
                            timestamp,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            textAlign: TextAlign.end,
                            style: type.caption.copyWith(
                              color: colors.textSecondary,
                            ),
                          ),
                        ),
                      ],
                    ),
                    SizedBox(height: spacing.space1),
                    Text(
                      preview,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: type.body.copyWith(color: colors.textSecondary),
                    ),
                    if (waiting || item.thread.status == 'paused') ...[
                      SizedBox(height: spacing.space2),
                      FlexibleBadge(
                        label: status,
                        tone: waiting
                            ? UmbraBadgeTone.info
                            : UmbraBadgeTone.warning,
                        icon: waiting
                            ? Icons.schedule_outlined
                            : Icons.pause_circle_outline,
                      ),
                    ],
                  ],
                ),
              ),
              SizedBox(width: spacing.space2),
              Padding(
                padding: EdgeInsets.only(top: spacing.space1),
                child: Icon(
                  Icons.chevron_right,
                  size: sizing.iconMd,
                  color: colors.textSecondary,
                ),
              ),
            ],
          ),
        ),
      ),
    );

    return Semantics(
      container: true,
      button: true,
      label: '$name. $status. $preview. $timestamp',
      child: ExcludeSemantics(
        child: showDivider
            ? Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  row,
                  Divider(height: spacing.space1, color: colors.border),
                ],
              )
            : row,
      ),
    );
  }
}
