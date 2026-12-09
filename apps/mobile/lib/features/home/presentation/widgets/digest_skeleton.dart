import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';

/// The Screen 27 Loading state: skeleton category groups shaped like the final
/// layout (Screen 27 Loading).
class DigestSkeleton extends StatelessWidget {
  const DigestSkeleton({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;

    return Semantics(
      label: l10n.digestLoading,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            UmbraSkeleton(height: spacing.space8),
            SizedBox(height: spacing.space2),
            UmbraSkeleton(height: spacing.space4, width: 180),
            SizedBox(height: spacing.space6),
            for (var group = 0; group < 3; group++) ...[
              UmbraSkeleton(height: spacing.space5, width: 140),
              SizedBox(height: spacing.space3),
              for (var row = 0; row < 2; row++) ...[
                UmbraSkeleton(height: spacing.space6),
                SizedBox(height: spacing.space2),
              ],
              SizedBox(height: spacing.space6),
            ],
          ],
        ),
      ),
    );
  }
}
