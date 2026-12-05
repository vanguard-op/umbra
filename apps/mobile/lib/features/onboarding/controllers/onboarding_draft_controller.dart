import 'package:flutter_riverpod/flutter_riverpod.dart';

/// Values that travel between Screens 2, 3, and 4 without entering the router
/// or a durable store.
///
/// The attestation token is single-use and short-lived; it lives in memory for
/// the sign-up step only. The email is kept so a duplicate-address response can
/// resume sign-in without retyping it.
class OnboardingDraft {
  const OnboardingDraft({this.attestationToken, this.email = ''});

  final String? attestationToken;
  final String email;

  OnboardingDraft copyWith({
    String? attestationToken,
    String? email,
    bool clearAttestation = false,
  }) {
    return OnboardingDraft(
      attestationToken: clearAttestation
          ? null
          : (attestationToken ?? this.attestationToken),
      email: email ?? this.email,
    );
  }
}

class OnboardingDraftController extends Notifier<OnboardingDraft> {
  @override
  OnboardingDraft build() => const OnboardingDraft();

  void setAttestationToken(String token) {
    state = state.copyWith(attestationToken: token);
  }

  void setEmail(String email) {
    state = state.copyWith(email: email);
  }

  /// A created account consumes the attestation token; nothing reuses it.
  void completeRegistration() {
    state = state.copyWith(clearAttestation: true);
  }

  void reset() {
    state = const OnboardingDraft();
  }
}

final onboardingDraftProvider =
    NotifierProvider<OnboardingDraftController, OnboardingDraft>(
      OnboardingDraftController.new,
    );
