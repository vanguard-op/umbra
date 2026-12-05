import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/telemetry/telemetry_event.dart';
import '../../../../core/telemetry/telemetry_providers.dart';
import '../../../../core/widgets/umbra_state_views.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/home_models.dart';
import 'relative_time.dart';

/// The next-action label Screen 7 declares for a row.
String threadNextAction(AppLocalizations l10n, ThreadListItem item) {
  if (item.waitingForOwner) {
    return l10n.threadStatusWaiting;
  }
  return switch (item.thread.status) {
    'paused' => l10n.threadStatusPaused,
    'closed' => l10n.threadStatusClosed,
    _ => l10n.threadStatusActive,
  };
}

UmbraBadgeTone _tone(ThreadListItem item) {
  if (item.waitingForOwner) {
    return UmbraBadgeTone.accent;
  }
  if (item.thread.status == 'paused') {
    return UmbraBadgeTone.warning;
  }
  return UmbraBadgeTone.neutral;
}

/// One conversation row, shared by Home and Conversations (Screens 6 and 7).
///
/// Opening a row is the moment a thread becomes readable by the owner, so the
/// tap reports `thread_opened` (EVT-009) before navigation. A waiting row takes
/// the tinted step that makes the next action visible; the last message keeps
/// the timestamp while it truncates to the declared line count.
class ThreadRow extends ConsumerWidget {
  const ThreadRow({
    super.key,
    required this.item,
    required this.now,
    this.compact = false,
  });

  final ThreadListItem item;
  final DateTime now;

  /// Home keeps a single preview line; Conversations allows the declared two.
  final bool compact;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final colors = tokens.colors;
    final space = tokens.spacing;
    final type = tokens.typography;
    final inset = space.space4;

    final name = item.counterpart?.displayName ?? l10n.threadFallbackName;
    final preview = item.lastMessage?.body ?? l10n.threadNoMessage;
    final action = threadNextAction(l10n, item);
    final waiting = item.waitingForOwner;

    return Material(
      color: waiting ? colors.dusk100 : colors.surfaceSecondary,
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(UmbraRadii.md),
        side: BorderSide(color: waiting ? colors.dusk300 : colors.border),
      ),
      child: InkWell(
        onTap: () => _open(context, ref),
        child: Padding(
          padding: EdgeInsets.all(inset),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.baseline,
                textBaseline: TextBaseline.alphabetic,
                children: [
                  Expanded(
                    child: Text(
                      name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: type.bodyLg.copyWith(
                        color: colors.textPrimary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                  SizedBox(width: space.space3),
                  Text(
                    formatRelativeTime(context, item.thread.lastMessageAt, now),
                    style: type.caption.copyWith(color: colors.textSecondary),
                  ),
                ],
              ),
              SizedBox(height: space.space1),
              Text(
                preview,
                maxLines: compact ? 1 : 2,
                overflow: TextOverflow.ellipsis,
                style: type.body.copyWith(color: colors.textSecondary),
              ),
              SizedBox(height: space.space3),
              Align(
                alignment: Alignment.centerLeft,
                child: UmbraStatusBadge(label: action, tone: _tone(item)),
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _open(BuildContext context, WidgetRef ref) {
    ref
        .read(telemetryClientProvider)
        .track(
          TelemetryEvents.threadOpened,
          properties: {'kind': item.thread.kind},
        );
    context.go('/threads/${Uri.encodeComponent(item.thread.id)}');
  }
}
