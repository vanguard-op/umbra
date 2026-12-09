import 'package:flutter/material.dart';

import '../../../../l10n/app_localizations.dart';
import '../../../home/presentation/widgets/flexible_badge.dart';
import '../activity_format.dart';

/// Screen 15 status label. The tone, glyph, and text travel together so colour
/// never carries the state alone.
///
/// The label wraps to a second line instead of overflowing when the system text
/// scale grows, so the newest status stays legible and prominent (Screen 15
/// Visual Focus, branding.md Accessibility).
class ActionStatusBadge extends StatelessWidget {
  const ActionStatusBadge({super.key, required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return FlexibleBadge(
      label: actionStatusLabel(l10n, status),
      tone: actionStatusTone(status),
      icon: actionStatusIcon(status),
    );
  }
}
