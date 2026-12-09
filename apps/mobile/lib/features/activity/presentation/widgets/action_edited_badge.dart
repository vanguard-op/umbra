import 'package:flutter/material.dart';

import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../home/presentation/widgets/flexible_badge.dart';

/// The marker that says the owner edited the plan before approving it
/// (Screen 15 Edited row, FEAT-008). It renders nothing for an unedited action
/// so call sites can place it unconditionally in a badge row.
class ActionEditedBadge extends StatelessWidget {
  const ActionEditedBadge({super.key, required this.isEdited});

  final bool isEdited;

  @override
  Widget build(BuildContext context) {
    if (!isEdited) {
      return const SizedBox.shrink();
    }
    return FlexibleBadge(
      label: AppLocalizations.of(context).activityEditedMarker,
      tone: UmbraBadgeTone.neutral,
      icon: Icons.edit_outlined,
    );
  }
}
