import 'package:flutter/material.dart';

import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../activity_format.dart';

/// Screen 15 status label. The tone, glyph, and text travel together so colour
/// never carries the state alone.
class ActionStatusBadge extends StatelessWidget {
  const ActionStatusBadge({super.key, required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return UmbraBadge(
      label: actionStatusLabel(l10n, status),
      tone: actionStatusTone(status),
      icon: actionStatusIcon(status),
    );
  }
}
