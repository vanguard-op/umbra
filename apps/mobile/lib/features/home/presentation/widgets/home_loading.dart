import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// The Home skeleton in the shape of the decision card and the thread rows
/// (Screen 6 Loading).
class HomeLoading extends StatelessWidget {
  const HomeLoading({super.key});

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
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            UmbraSkeleton(
              height: spacing.space8 * 2,
              borderRadius: UmbraRadii.lg,
            ),
            SizedBox(height: spacing.space6),
            UmbraSkeleton(width: spacing.space8 * 2, height: sizing.iconLg),
            SizedBox(height: spacing.space4),
            for (var index = 0; index < 3; index++) ...[
              if (index > 0) SizedBox(height: spacing.space4),
              Row(
                children: [
                  UmbraSkeleton(
                    width: sizing.buttonHeight,
                    height: sizing.buttonHeight,
                    borderRadius: UmbraRadii.full,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        UmbraSkeleton(height: spacing.space3),
                        SizedBox(height: spacing.space2),
                        FractionallySizedBox(
                          widthFactor: 0.7,
                          alignment: Alignment.centerLeft,
                          child: UmbraSkeleton(height: spacing.space2),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
            SizedBox(height: spacing.space6),
            UmbraSkeleton(width: spacing.space8 * 2, height: sizing.iconLg),
            SizedBox(height: spacing.space2),
            FractionallySizedBox(
              widthFactor: 0.55,
              alignment: Alignment.centerLeft,
              child: UmbraSkeleton(height: spacing.space2),
            ),
          ],
        ),
      ),
    );
  }
}
