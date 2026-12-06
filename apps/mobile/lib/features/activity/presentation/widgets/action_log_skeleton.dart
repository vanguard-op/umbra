import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// Screen 15 loading: a lead-card shape followed by rows with badge
/// placeholders (Screen 15 Loading).
class ActionLogSkeleton extends StatelessWidget {
  const ActionLogSkeleton({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      label: l10n.loadingLabel,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            UmbraSurface(
              tone: UmbraSurfaceTone.secondary,
              padding: EdgeInsets.all(spacing.space5),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  UmbraSkeleton(
                    width: spacing.space8 * 2,
                    height: spacing.space3,
                  ),
                  SizedBox(height: spacing.space3),
                  UmbraSkeleton(height: spacing.space5),
                  SizedBox(height: spacing.space2),
                  FractionallySizedBox(
                    widthFactor: 0.7,
                    alignment: Alignment.centerLeft,
                    child: UmbraSkeleton(height: spacing.space4),
                  ),
                ],
              ),
            ),
            SizedBox(height: spacing.space5),
            for (var index = 0; index < 4; index++) ...[
              if (index > 0) SizedBox(height: spacing.space4),
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  UmbraSkeleton(
                    width: sizing.buttonHeight,
                    height: sizing.buttonHeight,
                    borderRadius: UmbraRadii.md,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: UmbraSkeleton(height: spacing.space3),
                            ),
                            SizedBox(width: spacing.space3),
                            UmbraSkeleton(
                              width: sizing.iconLg * 2,
                              height: sizing.iconMd,
                              borderRadius: UmbraRadii.sm,
                            ),
                          ],
                        ),
                        SizedBox(height: spacing.space2),
                        FractionallySizedBox(
                          widthFactor: 0.55,
                          alignment: Alignment.centerLeft,
                          child: UmbraSkeleton(height: spacing.space2),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}
