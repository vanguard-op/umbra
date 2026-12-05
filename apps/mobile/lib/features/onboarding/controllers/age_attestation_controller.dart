import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/session/session_state.dart';
import '../data/onboarding_providers.dart';
import 'onboarding_draft_controller.dart';

/// The Age Attestation screen's declared states (Screen 2, FEAT-001).
sealed class AgeAttestationState {
  const AgeAttestationState();
}

final class AgeAttestationIdle extends AgeAttestationState {
  const AgeAttestationIdle();
}

final class AgeAttestationSubmitting extends AgeAttestationState {
  const AgeAttestationSubmitting();
}

final class AgeAttestationRecorded extends AgeAttestationState {
  const AgeAttestationRecorded({required this.activatedAccount});

  /// True when the statement activated an already signed-in pending account.
  final bool activatedAccount;
}

final class AgeAttestationUnderAge extends AgeAttestationState {
  const AgeAttestationUnderAge();
}

final class AgeAttestationFailed extends AgeAttestationState {
  const AgeAttestationFailed({this.failure, this.recorded = false});

  final ApiFailure? failure;

  /// True when the server recorded the statement but the refreshed account
  /// could not be read; the retry refreshes instead of re-submitting.
  final bool recorded;
}

class AgeAttestationController extends Notifier<AgeAttestationState> {
  @override
  AgeAttestationState build() => const AgeAttestationIdle();

  Future<void> attest() async {
    if (state is AgeAttestationSubmitting) {
      return;
    }
    state = const AgeAttestationSubmitting();

    final api = ref.read(onboardingApiProvider);
    final draft = ref.read(onboardingDraftProvider.notifier);
    final session = ref.read(onboardingSessionProvider);

    try {
      final attestation = await api.attestAge(isAdult: true);
      draft.setAttestationToken(attestation.attestationToken);

      final current = session.user;
      if (current != null && needsAgeAttestation(current)) {
        await _refreshActivatedAccount();
        return;
      }
      state = const AgeAttestationRecorded(activatedAccount: false);
    } on ApiException catch (error) {
      state = error.failure is ForbiddenFailure
          ? const AgeAttestationUnderAge()
          : AgeAttestationFailed(failure: error.failure);
    } catch (_) {
      state = const AgeAttestationFailed();
    }
  }

  /// Retries the account read after an activation whose refresh failed.
  Future<void> refreshAccount() async {
    if (state is AgeAttestationSubmitting) {
      return;
    }
    state = const AgeAttestationSubmitting();
    await _refreshActivatedAccount();
  }

  Future<void> _refreshActivatedAccount() async {
    final api = ref.read(onboardingApiProvider);
    final session = ref.read(onboardingSessionProvider);
    try {
      final user = await api.currentUser();
      await session.updateUser(user);
      state = const AgeAttestationRecorded(activatedAccount: true);
    } on ApiException catch (error) {
      state = AgeAttestationFailed(failure: error.failure, recorded: true);
    } catch (_) {
      state = const AgeAttestationFailed(recorded: true);
    }
  }

  /// The visitor states they are not an adult; Welcome explains the floor
  /// (FEAT-001 alternate path A, Screen 2 Under age).
  void stateUnderAge() {
    state = const AgeAttestationUnderAge();
  }

  void reset() {
    state = const AgeAttestationIdle();
  }
}

final ageAttestationControllerProvider =
    NotifierProvider<AgeAttestationController, AgeAttestationState>(
      AgeAttestationController.new,
    );
