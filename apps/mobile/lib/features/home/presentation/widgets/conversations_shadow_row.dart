import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/home_models.dart';
import '../../data/home_selection.dart';
import '../home_format.dart';

/// The owner's own shadow, pinned above the friend list (Screen 7 Shadow row).
///
/// It names the shadow and what waits on the owner: all quiet, a reply or a
/// spawned thread's approval, or a thread proposal naming the friend. Opening
/// it focuses the intent composer; a failed shadow read keeps the row and
/// offers a retry (Screen 7 Shadow row states).
class ConversationsShadowRow extends StatelessWidget {
  const ConversationsShadowRow({
    super.key,
    required this.shadowName,
    required this.state,
    required this.ownerThread,
    required this.proposal,
    required this.waitingOnApproval,
    required this.failed,
    required this.opening,
    required this.now,
    required this.onOpen,
    required this.onRetry,
  });

  final String? shadowName;
  final ShadowRowState state;
  final ThreadListItem? ownerThread;
  final HomeThreadProposal? proposal;
  final bool waitingOnApproval;
  final bool failed;
  final bool opening;
  final DateTime now;
  final VoidCallback onOpen;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final name = shadowName?.trim() ?? '';
    final displayName = name.isEmpty ? l10n.threadYourShadow : name;
    final lastMessageAt = ownerThread?.thread.lastMessageAt;
    final timestamp = lastMessageAt == null
        ? null
        : relativePast(l10n, lastMessageAt, now);

    final stateLabel = switch (state) {
      ShadowRowState.proposal => l10n.conversationsShadowProposalLabel,
      ShadowRowState.waiting => waitingOnApproval
          ? l10n.conversationsShadowWaitingApproval
          : l10n.conversationsShadowWaitingReply,
      ShadowRowState.quiet => l10n.conversationsShadowQuiet,
    };
    final detail = switch (state) {
      ShadowRowState.proposal when proposal != null =>
        l10n.conversationsShadowProposal(proposal!.recipientName),
      _ => null,
    };

    final row = Material(
      type: MaterialType.transparency,
      child: InkWell(
        onTap: opening ? null : onOpen,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        child: Container(
          constraints: BoxConstraints(minHeight: sizing.buttonHeight),
          padding: EdgeInsets.all(spacing.space3),
          decoration: BoxDecoration(
            color: colors.dusk100,
            borderRadius: BorderRadius.circular(UmbraRadii.md),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Padding(
                padding: EdgeInsets.only(top: spacing.space1),
                child: Icon(
                  Icons.nights_stay_outlined,
                  size: sizing.iconMd,
                  color: colors.dusk700,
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
                            displayName,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: type.bodyLg.copyWith(
                              color: colors.textPrimary,
                            ),
                          ),
                        ),
                        if (timestamp != null) ...[
                          SizedBox(width: spacing.space2),
                          Text(
                            timestamp,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            textAlign: TextAlign.end,
                            style: type.caption.copyWith(
                              color: colors.textSecondary,
                            ),
                          ),
                        ],
                      ],
                    ),
                    SizedBox(height: spacing.space1),
                    Text(
                      stateLabel,
                      style: type.label.copyWith(
                        color: state == ShadowRowState.quiet
                            ? colors.textSecondary
                            : colors.dusk700,
                      ),
                    ),
                    if (detail != null) ...[
                      SizedBox(height: spacing.space1),
                      Text(
                        detail,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: type.body.copyWith(color: colors.textPrimary),
                      ),
                    ],
                    if (failed) ...[
                      SizedBox(height: spacing.space2),
                      UmbraInlineNotice(
                        message: l10n.conversationsShadowLoadError,
                        tone: UmbraNoticeTone.warning,
                        actionLabel: l10n.retryLabel,
                        onAction: onRetry,
                      ),
                    ],
                  ],
                ),
              ),
              SizedBox(width: spacing.space2),
              Padding(
                padding: EdgeInsets.only(top: spacing.space1),
                child: opening
                    ? SizedBox(
                        width: sizing.iconMd,
                        height: sizing.iconMd,
                        child: CircularProgressIndicator(
                          color: colors.dusk700,
                          strokeWidth: spacing.space1 / 2,
                        ),
                      )
                    : Icon(
                        Icons.chevron_right,
                        size: sizing.iconMd,
                        color: colors.dusk700,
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
      liveRegion: state != ShadowRowState.quiet,
      label: [
        l10n.homeShadowHeading,
        displayName,
        stateLabel,
        ?detail,
        l10n.conversationsShadowOpen,
      ].join('. '),
      child: ExcludeSemantics(child: row),
    );
  }
}
