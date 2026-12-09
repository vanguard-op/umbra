import 'package:flutter/material.dart';

import '../../../../app/theme/umbra_theme.dart';
import '../../../../core/widgets/umbra_kit.dart';
import '../../../../l10n/app_localizations.dart';
import '../../../../theme/generated/umbra_tokens.dart';

/// Screen 25's loading skeleton: group rows with a count placeholder under
/// each name (Screen 25 Loading).
class FriendGroupsSkeleton extends StatelessWidget {
  const FriendGroupsSkeleton({super.key, this.rows = 4});

  final int rows;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      label: l10n.friendGroupsLoading,
      child: ExcludeSemantics(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            for (var index = 0; index < rows; index++) ...[
              if (index > 0) SizedBox(height: spacing.space4),
              Row(
                children: [
                  UmbraSkeleton(
                    width: sizing.iconMd,
                    height: sizing.iconMd,
                    borderRadius: UmbraRadii.sm,
                  ),
                  SizedBox(width: spacing.space3),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        UmbraSkeleton(height: spacing.space3),
                        SizedBox(height: spacing.space2),
                        FractionallySizedBox(
                          widthFactor: 0.35,
                          alignment: Alignment.centerLeft,
                          child: UmbraSkeleton(height: sizing.iconSm),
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

/// Screen 26's loading skeleton: a name field and member rows (Screen 26
/// Loading).
class GroupEditorSkeleton extends StatelessWidget {
  const GroupEditorSkeleton({super.key, this.rows = 3});

  final int rows;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;

    return Semantics(
      container: true,
      label: l10n.groupEditorLoading,
      child: ExcludeSemantics(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            UmbraSkeleton(
              height: sizing.inputHeight,
              borderRadius: UmbraRadii.md,
            ),
            SizedBox(height: spacing.space3),
            FractionallySizedBox(
              widthFactor: 0.4,
              alignment: Alignment.centerLeft,
              child: UmbraSkeleton(
                height: sizing.buttonHeight,
                borderRadius: UmbraRadii.md,
              ),
            ),
            SizedBox(height: spacing.space6),
            for (var index = 0; index < rows; index++) ...[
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
                          widthFactor: 0.3,
                          alignment: Alignment.centerLeft,
                          child: UmbraSkeleton(height: sizing.iconSm),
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
