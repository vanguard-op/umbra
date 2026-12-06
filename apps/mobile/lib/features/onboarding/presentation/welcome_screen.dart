import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/router/router_guard.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import 'widgets/onboarding_layout.dart';

/// Screen 1: the signed-out entry (FEAT-001, Flow 1).
///
/// The mark and the one-line promise own the first view; the two entry
/// actions sit below them and stay quieter. The declared Offline state shows
/// the static screen with a connection notice, and the Error state shows the
/// inline message a failed return path produces.
class WelcomeScreen extends ConsumerWidget {
  const WelcomeScreen({super.key, this.unresolvedLink = false});

  /// Renders the Screen 1 Error state when an inbound deep link could not be
  /// resolved to a destination. The router's unmatched-route fallback still
  /// owns links that match no screen at all.
  final bool unresolvedLink;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final sizing = context.umbraSize;
    final type = context.umbraType;

    // A return path that fails the guard's internal-path check is the deep
    // link this screen reports as unresolved.
    final routeState = GoRouterState.of(context);
    final returnPath = routeState.uri.queryParameters['from'];
    final showError =
        unresolvedLink ||
        routeState.error != null ||
        (returnPath != null && safeReturnPath(returnPath) == null);

    return OnboardingLayout(
      maxWidth: spacing.space8 * 10,
      footer: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          UmbraButton(
            label: l10n.welcomeCreateAccount,
            expand: true,
            onPressed: () => context.push(AppRoute.age.path),
          ),
          SizedBox(height: spacing.space2),
          UmbraButton(
            label: l10n.welcomeSignIn,
            variant: UmbraButtonVariant.ghost,
            expand: true,
            onPressed: () =>
                context.push('${AppRoute.signUp.path}?mode=sign-in'),
          ),
          SizedBox(height: spacing.space4),
          Text(
            l10n.welcomePrivacyNote,
            textAlign: TextAlign.center,
            style: type.caption.copyWith(color: colors.textSecondary),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(height: spacing.space7),
          Column(
            children: [
              UmbraBrandMark(
                size: sizing.iconLg * 4,
                semanticsLabel: l10n.welcomeBrandSemantics,
              ),
              SizedBox(height: spacing.space4),
              Text(
                l10n.appName,
                textAlign: TextAlign.center,
                style: type.display2.copyWith(color: colors.textPrimary),
              ),
            ],
          ),
          SizedBox(height: spacing.space7),
          Text(
            l10n.welcomeHeadline,
            textAlign: TextAlign.center,
            style: type.display1.copyWith(color: colors.textPrimary),
          ),
          SizedBox(height: spacing.space3),
          Text(
            l10n.welcomeBody,
            textAlign: TextAlign.center,
            style: type.bodyLg.copyWith(color: colors.textSecondary),
          ),
          if (showError) ...[
            SizedBox(height: spacing.space5),
            UmbraErrorState(
              headline: l10n.welcomeErrorHeadline,
              body: l10n.welcomeErrorBody,
              retryLabel: l10n.welcomeErrorAction,
              onRetry: () => context.go(AppRoute.welcome.path),
            ),
          ],
          SizedBox(height: spacing.space5),
        ],
      ),
    );
  }
}
