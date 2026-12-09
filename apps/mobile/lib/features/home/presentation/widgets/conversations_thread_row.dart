import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/home_models.dart';
import '../home_format.dart';
import 'conversation_row_text.dart';
import 'flexible_badge.dart';

/// One conversation row (Screen 7).
///
/// The next action is the row's primary line: a waiting row leads with the
/// pending decision, a paused or closed row carries its state, and the last
/// message stays the supporting line. The name keeps one weight across the
/// list so the action, not the first row, owns the focus.
class ConversationsThreadRow extends StatelessWidget {
  const ConversationsThreadRow({
    super.key,
    required this.item,
    required this.now,
    required this.currentUserId,
    required this.onOpen,
    this.focused = false,
    this.showDivider = false,
    this.spawned = false,
    this.shadowName,
  });

  final ThreadListItem item;
  final DateTime now;
  final String currentUserId;
  final VoidCallback onOpen;
  final bool focused;
  final bool showDivider;

  /// The thread was opened from a thread proposal (Screen 7 Thread row
  /// Spawned, FEAT-004).
  final bool spawned;

  /// The owner's shadow, named by the spawned marker when it is known.
  final String? shadowName;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;
    final l10n = AppLocalizations.of(context);
    final name = conversationRowName(l10n, item);
    final preview = conversationRowPreview(l10n, item);
    final pauseLabels = conversationRowPauseLabels(l10n, item, currentUserId);
    final statusAction = conversationRowNextAction(l10n, item);
    final nextAction = pauseLabels.isEmpty
        ? statusAction
        : '$statusAction. ${pauseLabels.join('. ')}';
    final timestamp = relativePast(l10n, item.thread.lastMessageAt, now);
    final waiting = item.waitingForOwner;
    final decision = conversationRowDecision(item);
    final paused = pauseLabels.isNotEmpty;
    final closed = item.thread.status == 'closed';

    final (leadingIcon, leadingColor) = switch (item.thread.status) {
      _ when waiting => (Icons.gavel_outlined, colors.dusk700),
      'paused' => (Icons.pause_circle_outline, colors.clay700),
      'closed' => (Icons.lock_outline, colors.textSecondary),
      _ => (Icons.chat_bubble_outline, colors.textSecondary),
    };

    // The row reads the same order it shows: who, why it waits, what waits,
    // and then the latest exchange (Screen 7 Waiting and Long text).
    final spawnedLabel = spawned
        ? l10n.conversationsSpawnedThread(
            (shadowName?.trim().isEmpty ?? true)
                ? l10n.threadYourShadow
                : shadowName!.trim(),
          )
        : null;

    final semanticsLabel = [
      name,
      nextAction,
      ?spawnedLabel,
      if (decision != null) ...[
        decision.actionDescription,
        actionCategoryLabel(l10n, decision.actionCategory),
        decisionCostLabel(l10n, decision),
        l10n.conversationsDecisionExpires(
          relativeFuture(l10n, decision.expiresAt, now),
        ),
      ],
      preview,
      timestamp,
    ].join('. ');

    final row = Material(
      type: MaterialType.transparency,
      child: InkWell(
        onTap: onOpen,
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        child: Container(
          constraints: BoxConstraints(minHeight: sizing.buttonHeight),
          decoration: BoxDecoration(
            // A waiting row is tinted rather than outlined: a one-sided
            // border on a rounded rect draws broken corner arcs at every
            // scale, and the tint keeps the row reading as one surface.
            color: waiting || focused
                ? colors.surfaceSecondary
                : colors.surface,
            borderRadius: BorderRadius.circular(UmbraRadii.md),
          ),
          padding: EdgeInsets.symmetric(
            horizontal: spacing.space3,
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
                    if (decision != null) ...[
                      FlexibleBadge(
                        label: statusAction,
                        tone: UmbraBadgeTone.info,
                        icon: Icons.schedule_outlined,
                      ),
                      SizedBox(height: spacing.space1),
                      Text(
                        name,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: type.label.copyWith(color: colors.textSecondary),
                      ),
                      SizedBox(height: spacing.space2),
                      // The pending action is the row's primary line, so it
                      // takes the largest type and ellipsizes after two lines.
                      Text(
                        decision.actionDescription,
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
                          FlexibleBadge(
                            label: actionCategoryLabel(
                              l10n,
                              decision.actionCategory,
                            ),
                          ),
                          Text(
                            decisionCostLabel(l10n, decision),
                            style: type.label.copyWith(
                              color: colors.textSecondary,
                            ),
                          ),
                          Text(
                            l10n.conversationsDecisionExpires(
                              relativeFuture(l10n, decision.expiresAt, now),
                            ),
                            style: type.caption.copyWith(
                              color: colors.textSecondary,
                            ),
                          ),
                        ],
                      ),
                      if (paused) ...[
                        SizedBox(height: spacing.space2),
                        _PauseBadges(labels: pauseLabels),
                      ],
                      SizedBox(height: spacing.space2),
                      _PreviewLine(preview: preview, timestamp: timestamp),
                    ] else ...[
                      if (paused) ...[
                        _PauseBadges(labels: pauseLabels),
                        SizedBox(height: spacing.space2),
                      ],
                      LayoutBuilder(
                        builder: (context, constraints) => Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(
                              child: Text(
                                name,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: type.bodyLg.copyWith(
                                  color: colors.textPrimary,
                                ),
                              ),
                            ),
                            SizedBox(width: spacing.space2),
                            // The timestamp keeps a bounded share so the
                            // largest text scale ellipsizes it instead of
                            // overflowing.
                            ConstrainedBox(
                              constraints: BoxConstraints(
                                maxWidth: constraints.maxWidth * 0.4,
                              ),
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
                      ),
                      if (waiting) ...[
                        SizedBox(height: spacing.space1),
                        _NextAction(
                          label: nextAction,
                          icon: Icons.schedule_outlined,
                          color: colors.dusk700,
                          emphasise: true,
                        ),
                      ],
                      SizedBox(height: spacing.space1),
                      Text(
                        preview,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: type.body.copyWith(
                          color: waiting
                              ? colors.textPrimary
                              : colors.textSecondary,
                        ),
                      ),
                      if (spawnedLabel != null) ...[
                        SizedBox(height: spacing.space2),
                        FlexibleBadge(
                          label: spawnedLabel,
                          tone: UmbraBadgeTone.info,
                          icon: Icons.auto_awesome_outlined,
                        ),
                      ],
                      if (!waiting && closed) ...[
                        SizedBox(height: spacing.space2),
                        FlexibleBadge(
                          label: statusAction,
                          tone: UmbraBadgeTone.neutral,
                          icon: Icons.lock_outline,
                        ),
                      ],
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
      label: semanticsLabel,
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

/// Every cause holding a paused row, so the label names the pause and never
/// reads as a bare state (Screen 7 Thread row Paused).
class _PauseBadges extends StatelessWidget {
  const _PauseBadges({required this.labels});

  final List<String> labels;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    return Wrap(
      spacing: spacing.space1,
      runSpacing: spacing.space1,
      children: [
        for (final label in labels)
          FlexibleBadge(
            label: label,
            tone: UmbraBadgeTone.warning,
            icon: Icons.pause_circle_outline,
          ),
      ],
    );
  }
}

/// The latest message and its time beneath a decision summary.
class _PreviewLine extends StatelessWidget {
  const _PreviewLine({required this.preview, required this.timestamp});

  final String preview;
  final String timestamp;

  @override
  Widget build(BuildContext context) {
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    return LayoutBuilder(
      builder: (context, constraints) => Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Text(
              preview,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: type.body.copyWith(color: colors.textSecondary),
            ),
          ),
          SizedBox(width: spacing.space2),
          ConstrainedBox(
            constraints: BoxConstraints(maxWidth: constraints.maxWidth * 0.4),
            child: Text(
              timestamp,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              textAlign: TextAlign.end,
              style: type.caption.copyWith(color: colors.textSecondary),
            ),
          ),
        ],
      ),
    );
  }
}

class _NextAction extends StatelessWidget {
  const _NextAction({
    required this.label,
    required this.icon,
    required this.color,
    this.emphasise = false,
  });

  final String label;
  final IconData icon;
  final Color color;
  final bool emphasise;

  @override
  Widget build(BuildContext context) {
    final spacing = context.umbraSpace;
    final type = context.umbraType;
    return Row(
      children: [
        Icon(icon, size: context.umbraSize.iconSm, color: color),
        SizedBox(width: spacing.space1),
        Expanded(
          child: Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: (emphasise ? type.label : type.caption).copyWith(
              color: color,
            ),
          ),
        ),
      ],
    );
  }
}
