import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../l10n/app_localizations.dart';

/// The Session app bar's Threads action (Screen 8 App bar; FEAT-004, Flow 12).
///
/// The badge counts the threads dispatched from this session that are still
/// open; a closed thread is listed in the sheet but does not inflate the
/// count. The tooltip is the stable accessible name.
class ThreadsAction extends StatelessWidget {
  const ThreadsAction({
    super.key,
    required this.openCount,
    required this.onPressed,
  });

  final int openCount;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    return IconButton(
      key: const Key('threads-action'),
      tooltip: l10n.threadsTitle,
      onPressed: onPressed,
      icon: Badge.count(
        count: openCount,
        isLabelVisible: openCount > 0,
        backgroundColor: colors.dusk700,
        textColor: colors.surface,
        child: const Icon(Icons.forum_outlined),
      ),
    );
  }
}
