import 'package:flutter/material.dart';

import '../../l10n/app_localizations.dart';
import '../theme/umbra_theme.dart';

/// The signed-out entry point before the onboarding feature contributes
/// Screens 1-5. It keeps the brand introduction and the first way forward.
class SignedOutLanding extends StatelessWidget {
  const SignedOutLanding({super.key, this.onContinue});

  final VoidCallback? onContinue;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final type = tokens.typography;
    final space = tokens.spacing;
    final horizontal = space.space5;

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: space.space8 * 8),
            child: Padding(
              padding: EdgeInsets.symmetric(horizontal: horizontal),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Semantics(
                    header: true,
                    child: Text(
                      l10n.appName,
                      style: type.display1.copyWith(
                        color: tokens.colors.textPrimary,
                      ),
                    ),
                  ),
                  SizedBox(height: space.space3),
                  Text(
                    l10n.homeTagline,
                    textAlign: TextAlign.center,
                    style: type.bodyLg.copyWith(
                      color: tokens.colors.textSecondary,
                    ),
                  ),
                  if (onContinue != null) ...[
                    SizedBox(height: space.space7),
                    FilledButton(
                      onPressed: onContinue,
                      child: Text(l10n.getStartedLabel),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
