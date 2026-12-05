import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/router/router_guard.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_state.dart';
import '../../../l10n/app_localizations.dart';
import '../../../theme/generated/umbra_tokens.dart';
import '../controllers/age_attestation_controller.dart';
import '../data/onboarding_providers.dart';
import 'widgets/onboarding_layout.dart';

/// Screen 2: Age Attestation.
///
/// The confirmation control and the explanation of the age floor own the
/// screen (FEAT-001, Flow 1 alternate path A).
class AgeAttestationScreen extends ConsumerStatefulWidget {
  const AgeAttestationScreen({super.key});

  @override
  ConsumerState<AgeAttestationScreen> createState() =>
      _AgeAttestationScreenState();
}

class _AgeAttestationScreenState extends ConsumerState<AgeAttestationScreen> {
  bool _confirmed = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final tokens = context.umbra;
    final state = ref.watch(ageAttestationControllerProvider);
    final session = ref.watch(onboardingSessionProvider);
    final user = session.user;
    final pending = user != null && needsAgeAttestation(user);
    final online = ref.watch(isOnlineProvider) != false;
    final from = GoRouterState.of(context).uri.queryParameters['from'];
    final returnPath = safeReturnPath(from);

    ref.listen(ageAttestationControllerProvider, (previous, next) {
      if (next is AgeAttestationRecorded) {
        if (next.activatedAccount) {
          context.go(AppRoute.home.path);
        } else {
          context.go(_withFrom(AppRoute.signUp.path, returnPath));
        }
      }
    });

    final busy = state is AgeAttestationSubmitting;
    final underAge = state is AgeAttestationUnderAge;

    return OnboardingScaffold(
      title: l10n.ageAppBarTitle,
      onBack: () => _back(context, pending),
      child: underAge
          ? _AgeFloor(l10n: l10n)
          : Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (!online) ...[
                  const OnboardingOfflineNotice(),
                  SizedBox(height: tokens.spacing.space5),
                ],
                OnboardingHeading(
                  headline: pending
                      ? l10n.agePendingHeadline
                      : l10n.ageHeadline,
                  body: pending ? l10n.agePendingBody : l10n.ageBody,
                ),
                SizedBox(height: tokens.spacing.space7),
                OnboardingCard(
                  child: Semantics(
                    container: true,
                    child: CheckboxListTile(
                      value: _confirmed,
                      onChanged: busy
                          ? null
                          : (value) =>
                                setState(() => _confirmed = value ?? false),
                      controlAffinity: ListTileControlAffinity.leading,
                      contentPadding: EdgeInsets.zero,
                      title: Text(
                        l10n.ageConfirmLabel,
                        style: tokens.typography.bodyLg.copyWith(
                          color: tokens.colors.textPrimary,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      secondary: Icon(
                        Icons.verified_user_outlined,
                        color: tokens.colors.dusk500,
                        size: tokens.sizing.iconLg,
                      ),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(UmbraRadii.md),
                      ),
                    ),
                  ),
                ),
                SizedBox(height: tokens.spacing.space5),
                if (state is AgeAttestationFailed) ...[
                  Builder(
                    builder: (context) {
                      final failed = state;
                      return OnboardingError(
                        message: _errorMessage(l10n, failed.failure),
                        onRetry: busy
                            ? null
                            : () => failed.recorded
                                  ? ref
                                        .read(
                                          ageAttestationControllerProvider
                                              .notifier,
                                        )
                                        .refreshAccount()
                                  : ref
                                        .read(
                                          ageAttestationControllerProvider
                                              .notifier,
                                        )
                                        .attest(),
                        showSupport: true,
                      );
                    },
                  ),
                  SizedBox(height: tokens.spacing.space3),
                  Text(
                    l10n.ageSupportBody,
                    style: tokens.typography.caption.copyWith(
                      color: tokens.colors.textSecondary,
                    ),
                  ),
                  SizedBox(height: tokens.spacing.space5),
                ],
                OnboardingPrimaryButton(
                  label: pending ? l10n.agePendingAction : l10n.ageContinue,
                  busy: busy,
                  onPressed: !_confirmed || !online
                      ? null
                      : () => ref
                            .read(ageAttestationControllerProvider.notifier)
                            .attest(),
                ),
                SizedBox(height: tokens.spacing.space2),
                TextButton(
                  onPressed: busy
                      ? null
                      : () => ref
                            .read(ageAttestationControllerProvider.notifier)
                            .stateUnderAge(),
                  style: TextButton.styleFrom(
                    minimumSize: Size(0, tokens.sizing.buttonHeight),
                  ),
                  child: Text(l10n.ageUnderAgeLink),
                ),
              ],
            ),
    );
  }

  String _errorMessage(AppLocalizations l10n, ApiFailure? failure) {
    return failure?.detail ?? l10n.onboardingGenericError;
  }

  String _withFrom(String path, String? from) {
    if (from == null) {
      return path;
    }
    return '$path?from=${Uri.encodeQueryComponent(from)}';
  }

  Future<void> _back(BuildContext context, bool pending) async {
    if (pending) {
      await ref.read(onboardingSessionProvider).signOut();
    }
    if (!context.mounted) {
      return;
    }
    context.go(AppRoute.welcome.path);
  }
}

class _AgeFloor extends StatelessWidget {
  const _AgeFloor({required this.l10n});

  final AppLocalizations l10n;

  @override
  Widget build(BuildContext context) {
    final tokens = context.umbra;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(height: tokens.spacing.space8),
        Icon(
          Icons.shield_outlined,
          size: tokens.spacing.space8,
          color: tokens.colors.dusk500,
        ),
        SizedBox(height: tokens.spacing.space5),
        OnboardingHeading(
          headline: l10n.ageFloorHeadline,
          body: l10n.ageFloorBody,
          alignment: TextAlign.center,
        ),
        SizedBox(height: tokens.spacing.space7),
        ConstrainedBox(
          constraints: BoxConstraints(maxWidth: tokens.spacing.space8 * 7),
          child: Align(
            alignment: Alignment.center,
            child: OnboardingPrimaryButton(
              label: l10n.ageFloorAction,
              onPressed: () => context.go(AppRoute.welcome.path),
            ),
          ),
        ),
      ],
    );
  }
}
