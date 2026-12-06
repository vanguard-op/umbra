import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../core/widgets/umbra_asset_icon.dart';
import '../../core/widgets/umbra_button.dart';
import '../../core/widgets/umbra_scaffold.dart';
import '../../l10n/app_localizations.dart';
import '../router/app_route.dart';
import '../theme/umbra_theme.dart';

/// A minimal signed-out landing for the routes that have no onboarding screen
/// registered yet.
///
/// It shows the brand mark, the product name and tagline, and one primary
/// action. The supplied [onContinue] owns the next step; without one, the
/// action advances to Age Attestation, the first gate after Welcome.
class SignedOutLanding extends StatelessWidget {
  const SignedOutLanding({super.key, this.onContinue});

  final VoidCallback? onContinue;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    final continueAction = onContinue ?? () => context.go(AppRoute.age.path);

    return UmbraScaffold(
      body: Center(
        child: Padding(
          padding: EdgeInsets.symmetric(horizontal: spacing.space5),
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: spacing.space8 * 6),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                UmbraBrandMark(
                  size: sizing.iconLg * 4,
                  semanticsLabel: l10n.welcomeBrandSemantics,
                ),
                SizedBox(height: spacing.space5),
                Text(
                  l10n.appName,
                  textAlign: TextAlign.center,
                  style: type.display2.copyWith(color: colors.textPrimary),
                ),
                SizedBox(height: spacing.space2),
                Text(
                  l10n.homeTagline,
                  textAlign: TextAlign.center,
                  style: type.bodyLg.copyWith(color: colors.textSecondary),
                ),
                SizedBox(height: spacing.space7),
                UmbraButton(
                  label: l10n.getStartedLabel,
                  onPressed: continueAction,
                  expand: true,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
