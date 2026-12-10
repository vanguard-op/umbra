import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../home/presentation/widgets/flexible_badge.dart';
import '../../data/thread_models.dart';
import '../thread_format.dart';

/// The Threads sheet: every thread the owner's shadow dispatched from this
/// session, with the friend, run state, and latest activity (Screen 8 Threads
/// Bottom sheet; FEAT-004, Flow 12).
///
/// A row returns the thread id to the screen that opened the sheet, which
/// pushes the thread and re-reads the session on return. The sheet carries no
/// friend message text; the thread screen owns that.
abstract final class ThreadsSheet {
  static Future<String?> show(
    BuildContext context, {
    required List<ThreadProposalCardEntity> threads,
    required DateTime now,
  }) {
    final l10n = AppLocalizations.of(context);
    return UmbraSheet.show<String>(
      context,
      title: l10n.threadsTitle,
      subtitle: threads.isEmpty ? null : l10n.threadsSubtitle,
      child: _ThreadsBody(threads: threads, now: now),
    );
  }
}

class _ThreadsBody extends StatelessWidget {
  const _ThreadsBody({required this.threads, required this.now});

  final List<ThreadProposalCardEntity> threads;
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    if (threads.isEmpty) {
      return UmbraInlineNotice(
        message: l10n.threadsEmpty,
        tone: UmbraNoticeTone.neutral,
        icon: Icons.forum_outlined,
      );
    }
    return Flexible(
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            for (var index = 0; index < threads.length; index++)
              _ThreadRow(
                card: threads[index],
                now: now,
                showDivider: index < threads.length - 1,
              ),
          ],
        ),
      ),
    );
  }
}

class _ThreadRow extends StatelessWidget {
  const _ThreadRow({
    required this.card,
    required this.now,
    required this.showDivider,
  });

  final ThreadProposalCardEntity card;
  final DateTime now;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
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
    final activity = l10n.threadSpawnedLastReply(
      relativePast(l10n, thread.lastMessageAt, now),
    );

    return Semantics(
      container: true,
      button: true,
      label: [card.recipient.displayName, statusLabel, activity].join('. '),
      child: ExcludeSemantics(
        child: UmbraListRow(
          title: card.recipient.displayName,
          subtitle: activity,
          leading: Icon(
            Icons.forum_outlined,
            size: sizing.iconMd,
            color: colors.dusk700,
          ),
          trailing: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              FlexibleBadge(label: statusLabel, tone: tone),
              SizedBox(width: spacing.space2),
              Icon(
                Icons.chevron_right,
                size: sizing.iconMd,
                color: colors.textSecondary,
              ),
            ],
          ),
          onTap: () => Navigator.of(context).pop(thread.id),
          showDivider: showDivider,
        ),
      ),
    );
  }
}
