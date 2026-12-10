import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../home/data/home_models.dart';
import '../../../home/presentation/widgets/conversation_row_text.dart';
import '../thread_format.dart';

/// What the Sessions sheet returns to Conversations (Screen 7 Sessions bottom
/// sheet; FEAT-004, Flow 12).
///
/// A session row returns the id to open; the pinned New session row returns
/// no id, and the screen creates a session before it opens anything.
class SessionsSheetResult {
  const SessionsSheetResult.open(String this.threadId);

  const SessionsSheetResult.create() : threadId = null;

  /// The session to open, or null when the owner asked for a new one.
  final String? threadId;
}

/// The Sessions sheet: New session pinned first, then the owner's sessions
/// with their shadow, newest first.
///
/// A row names the session by the title its first owner message gave it, or
/// New chat while it holds none, and when it started. The sheet carries no
/// message text; the session screen owns that.
abstract final class SessionsSheet {
  static Future<SessionsSheetResult?> show(
    BuildContext context, {
    required String shadowName,
    required List<ThreadListItem> sessions,
    required DateTime now,
  }) {
    final l10n = AppLocalizations.of(context);
    return UmbraSheet.show<SessionsSheetResult>(
      context,
      title: l10n.conversationsSessionsTitle(shadowName),
      child: _SessionsBody(
        shadowName: shadowName,
        sessions: sessions,
        now: now,
      ),
    );
  }
}

class _SessionsBody extends StatelessWidget {
  const _SessionsBody({
    required this.shadowName,
    required this.sessions,
    required this.now,
  });

  final String shadowName;
  final List<ThreadListItem> sessions;
  final DateTime now;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    // New session stays pinned above the scrolling session rows, so every
    // state of the sheet keeps one way to start one (Screen 7 Sessions
    // bottom sheet).
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        UmbraListRow(
          title: l10n.conversationsNewSession,
          leading: Icon(Icons.add, size: sizing.iconMd, color: colors.dusk700),
          onTap: () =>
              Navigator.of(context).pop(const SessionsSheetResult.create()),
        ),
        if (sessions.isEmpty) ...[
          SizedBox(height: spacing.space3),
          Text(
            l10n.conversationsSessionsEmpty(shadowName),
            style: context.umbraType.body.copyWith(color: colors.textSecondary),
          ),
        ] else
          Flexible(
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  for (var index = 0; index < sessions.length; index++)
                    _SessionRow(
                      item: sessions[index],
                      now: now,
                      showDivider: index < sessions.length - 1,
                    ),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

class _SessionRow extends StatelessWidget {
  const _SessionRow({
    required this.item,
    required this.now,
    required this.showDivider,
  });

  final ThreadListItem item;
  final DateTime now;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final sizing = context.umbraSize;
    final title = sessionTitle(l10n, item);
    final started = l10n.conversationsSessionStarted(
      relativePast(l10n, item.thread.createdAt, now),
    );

    return Semantics(
      container: true,
      button: true,
      label: [title, started].join('. '),
      child: ExcludeSemantics(
        child: UmbraListRow(
          title: title,
          subtitle: started,
          leading: Icon(
            Icons.chat_bubble_outline,
            size: sizing.iconMd,
            color: colors.dusk700,
          ),
          trailing: Icon(
            Icons.chevron_right,
            size: sizing.iconMd,
            color: colors.textSecondary,
          ),
          onTap: () =>
              Navigator.of(context)
                  .pop(SessionsSheetResult.open(item.thread.id)),
          showDivider: showDivider,
        ),
      ),
    );
  }
}
