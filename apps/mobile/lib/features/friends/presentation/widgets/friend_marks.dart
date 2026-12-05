import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_state_views.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';
import '../../data/friends_format.dart';

/// The consent scope beside a friend (Screen 9 Visual Focus).
///
/// Colour never carries the meaning alone: the badge pairs its tone with the
/// scope label, so a reader who cannot distinguish the shade still knows the
/// scope.
class ConsentBadge extends StatelessWidget {
  const ConsentBadge({super.key, required this.consent});

  final String consent;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tone = switch (consent) {
      'none' => UmbraBadgeTone.warning,
      'persistent' => UmbraBadgeTone.success,
      _ => UmbraBadgeTone.accent,
    };
    return UmbraStatusBadge(
      label: consentBadgeLabel(l10n, consent),
      tone: tone,
    );
  }
}

/// The local initials mark a friend row uses; C-001 revision 2 keeps another
/// person's photo path server-side (NFR-038).
class FriendAvatar extends StatelessWidget {
  const FriendAvatar({super.key, required this.displayName, this.size});

  final String displayName;
  final double? size;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;
    final resolvedSize = size ?? tokens.sizing.inputHeight;

    return ExcludeSemantics(
      child: Container(
        width: resolvedSize,
        height: resolvedSize,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: colors.dusk100,
          borderRadius: BorderRadius.circular(UmbraRadii.full),
        ),
        child: Text(
          friendInitials(displayName),
          style: tokens.typography.label.copyWith(
            color: colors.dusk700,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    );
  }
}
