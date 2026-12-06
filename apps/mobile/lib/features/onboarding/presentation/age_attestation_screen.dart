import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/router/app_route.dart';
import '../../../app/theme/umbra_theme.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_state.dart';
import '../../../core/widgets/umbra_kit.dart';
import '../../../l10n/app_localizations.dart';
import '../controllers/age_attestation_controller.dart';
import '../data/onboarding_providers.dart';
import 'widgets/onboarding_layout.dart';
import 'widgets/onboarding_support.dart';

/// Screen 2: the adult attestation (FEAT-001, Flow 1).
///
/// The confirmation control and the age-floor explanation own the screen. A
/// signed-in account without a recorded attestation sees the Pending account
/// state naming the actions it is blocked from until it confirms.
class AgeAttestationScreen extends ConsumerStatefulWidget {
  const AgeAttestationScreen({super.key});

  @override
  ConsumerState<AgeAttestationScreen> createState() =>
      _AgeAttestationScreenState();
}

class _AgeAttestationScreenState extends ConsumerState<AgeAttestationScreen> {
  bool _confirmed = false;
  bool _navigated = false;

  @override
  void initState() {
    super.initState();
    // A fresh visit always starts from the unconfirmed Empty state. The reset
    // runs after the first frame because a provider must not change while the
    // widget tree is building.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        ref.read(ageAttestationControllerProvider.notifier).reset();
      }
    });
  }

  void _setConfirmed(bool? value) {
    if (value == null) {
      return;
    }
    setState(() => _confirmed = value);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final colors = context.umbraColors;
    final spacing = context.umbraSpace;
    final type = context.umbraType;

    final state = ref.watch(ageAttestationControllerProvider);
    final session = ref.watch(onboardingSessionProvider);
    final online = ref.watch(isOnlineProvider) ?? true;
    final submitting = state is AgeAttestationSubmitting;
    final underAge = state is AgeAttestationUnderAge;
    final failed = state is AgeAttestationFailed ? state : null;
    final user = session.user;
    final pending = user != null && needsAgeAttestation(user);

    ref.listen<AgeAttestationState>(ageAttestationControllerProvider, (
      previous,
      next,
    ) {
      if (next is AgeAttestationRecorded && !_navigated) {
        _navigated = true;
        context.go(
          next.activatedAccount ? AppRoute.home.path : AppRoute.signUp.path,
        );
      }
    });

    final appBar = UmbraAppBar(
      title: l10n.ageAppBarTitle,
      leading: OnboardingBackButton(fallbackPath: AppRoute.welcome.path),
    );

    if (underAge) {
      return OnboardingLayout(
        appBar: appBar,
        footer: UmbraButton(
          label: l10n.ageFloorAction,
          expand: true,
          onPressed: () => context.go(AppRoute.welcome.path),
        ),
        child: OnboardingStepHeader(
          title: l10n.ageFloorHeadline,
          body: l10n.ageFloorBody,
        ),
      );
    }

    final canContinue = _confirmed && online && !submitting;

    return OnboardingLayout(
      appBar: appBar,
      footer: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          UmbraButton(
            label: pending ? l10n.agePendingAction : l10n.ageContinue,
            expand: true,
            loading: submitting,
            onPressed: canContinue
                ? () => ref
                      .read(ageAttestationControllerProvider.notifier)
                      .attest()
                : null,
          ),
          if (!pending) ...[
            SizedBox(height: spacing.space2),
            UmbraButton(
              label: l10n.ageUnderAgeLink,
              variant: UmbraButtonVariant.ghost,
              expand: true,
              onPressed: submitting
                  ? null
                  : () => ref
                        .read(ageAttestationControllerProvider.notifier)
                        .stateUnderAge(),
            ),
          ],
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OnboardingStepHeader(
            title: pending ? l10n.agePendingHeadline : l10n.ageHeadline,
            body: pending ? l10n.agePendingBody : l10n.ageBody,
          ),
          SizedBox(height: spacing.space6),
          UmbraSurface(
            tone: UmbraSurfaceTone.secondary,
            border: true,
            padding: EdgeInsets.all(spacing.space4),
            onTap: submitting ? null : () => _setConfirmed(!_confirmed),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                Checkbox(
                  value: _confirmed,
                  onChanged: submitting ? null : _setConfirmed,
                  materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  visualDensity: VisualDensity.compact,
                ),
                SizedBox(width: spacing.space3),
                Expanded(
                  child: Text(
                    l10n.ageConfirmLabel,
                    style: type.bodyLg.copyWith(color: colors.textPrimary),
                  ),
                ),
              ],
            ),
          ),
          if (failed != null) ...[
            SizedBox(height: spacing.space4),
            UmbraErrorState(
              headline: l10n.onboardingGenericError,
              body: l10n.ageSupportBody,
              retryLabel: l10n.retryLabel,
              onRetry: () {
                final controller = ref.read(
                  ageAttestationControllerProvider.notifier,
                );
                if (failed.recorded) {
                  controller.refreshAccount();
                } else {
                  controller.attest();
                }
              },
              supportLabel: l10n.supportLinkLabel,
              onSupport: () {
                openOnboardingSupport(context);
              },
            ),
          ],
        ],
      ),
    );
  }
}
