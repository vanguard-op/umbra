import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/router/router_guard.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import 'widgets/onboarding_layout.dart';

/// Screen 1: Welcome.
///
/// The Umbra mark and the one line that explains what a shadow does own the
/// first view; the two entry actions stay quieter (FEAT-001, Flow 1).
class WelcomeScreen extends ConsumerWidget {
  const WelcomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final online = ref.watch(isOnlineProvider) != false;
    final from = GoRouterState.of(context).uri.queryParameters['from'];
    final returnPath = safeReturnPath(from);
    final showLinkError = from != null && from.isNotEmpty && returnPath == null;
    final width = MediaQuery.sizeOf(context).width;
    final deviceClass = umbraDeviceClassForWidth(width);

    final content = _WelcomeContent(
      l10n: l10n,
      online: online,
      showLinkError: showLinkError,
      onCreateAccount: online
          ? () => context.go(_withFrom(AppRoute.age.path, returnPath))
          : null,
      onSignIn: online
          ? () => context.go(
              _withFrom('${AppRoute.signUp.path}?mode=sign-in', returnPath),
            )
          : null,
      onStartAgain: () => context.go(AppRoute.welcome.path),
    );

    if (deviceClass == UmbraDeviceClass.mobile) {
      return OnboardingScaffold(
        showBack: false,
        maxWidth: tokens.spacing.space8 * 8,
        child: Column(
          children: [
            SizedBox(height: tokens.spacing.space7),
            const BrandMarkPlate(),
            SizedBox(height: tokens.spacing.space6),
            content,
            SizedBox(height: tokens.spacing.space7),
          ],
        ),
      );
    }

    return OnboardingScaffold(
      showBack: false,
      maxWidth: tokens.spacing.space8 * 15,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Expanded(
            flex: 5,
            child: Center(
              child: BrandMarkPlate(
                size: deviceClass == UmbraDeviceClass.desktop
                    ? tokens.spacing.space8 * 3.75
                    : tokens.spacing.space8 * 3,
              ),
            ),
          ),
          SizedBox(width: tokens.spacing.space8),
          Expanded(flex: 4, child: content),
        ],
      ),
    );
  }

  String _withFrom(String path, String? from) {
    if (from == null) {
      return path;
    }
    final separator = path.contains('?') ? '&' : '?';
    return '$path${separator}from=${Uri.encodeQueryComponent(from)}';
  }
}

class _WelcomeContent extends StatelessWidget {
  const _WelcomeContent({
    required this.l10n,
    required this.online,
    required this.showLinkError,
    required this.onCreateAccount,
    required this.onSignIn,
    required this.onStartAgain,
  });

  final AppLocalizations l10n;
  final bool online;
  final bool showLinkError;
  final VoidCallback? onCreateAccount;
  final VoidCallback? onSignIn;
  final VoidCallback onStartAgain;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    final colors = tokens.colors;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (!online) ...[
          const OnboardingOfflineNotice(),
          SizedBox(height: tokens.spacing.space5),
        ],
        if (showLinkError) ...[
          OnboardingError(
            message: l10n.welcomeErrorHeadline,
            actionLabel: l10n.welcomeErrorAction,
            onAction: onStartAgain,
          ),
          SizedBox(height: tokens.spacing.space3),
          Text(
            l10n.welcomeErrorBody,
            style: tokens.typography.body.copyWith(color: colors.textSecondary),
          ),
          SizedBox(height: tokens.spacing.space6),
        ],
        Text(
          l10n.appName,
          style: tokens.typography.heading1.copyWith(
            color: colors.textPrimary,
            letterSpacing: tokens.spacing.space1 / 2,
          ),
        ),
        SizedBox(height: tokens.spacing.space3),
        Semantics(
          header: true,
          child: Text(
            l10n.welcomeHeadline,
            style: tokens.typography.display1.copyWith(
              color: colors.textPrimary,
            ),
          ),
        ),
        SizedBox(height: tokens.spacing.space4),
        Text(
          l10n.welcomeBody,
          style: tokens.typography.bodyLg.copyWith(color: colors.textSecondary),
        ),
        SizedBox(height: tokens.spacing.space7),
        ConstrainedBox(
          constraints: BoxConstraints(maxWidth: tokens.spacing.space8 * 7),
          child: OnboardingPrimaryButton(
            label: l10n.welcomeCreateAccount,
            onPressed: onCreateAccount,
          ),
        ),
        SizedBox(height: tokens.spacing.space2),
        ConstrainedBox(
          constraints: BoxConstraints(maxWidth: tokens.spacing.space8 * 7),
          child: TextButton(
            onPressed: onSignIn,
            style: TextButton.styleFrom(
              minimumSize: Size(0, tokens.sizing.buttonHeight),
            ),
            child: Text(l10n.welcomeSignIn),
          ),
        ),
        SizedBox(height: tokens.spacing.space6),
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              Icons.people_outline,
              size: tokens.sizing.iconSm,
              color: colors.textSecondary,
            ),
            SizedBox(width: tokens.spacing.space2),
            Expanded(
              child: Text(
                l10n.welcomePrivacyNote,
                style: tokens.typography.caption.copyWith(
                  color: colors.textSecondary,
                ),
              ),
            ),
          ],
        ),
      ],
    );
  }
}
