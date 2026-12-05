import '../api/api_models.dart';

/// The two states the router guards need: signed out, or signed in with the
/// owner's projection (C-001 UserView).
sealed class SessionState {
  const SessionState();

  User? get user;

  bool get isSignedIn => user != null;
}

final class SignedOut extends SessionState {
  const SignedOut();

  @override
  User? get user => null;
}

final class SignedIn extends SessionState {
  const SignedIn(this.user);

  @override
  final User user;
}

/// An unattested account cannot leave Age Attestation (FEAT-001, Screen 2).
bool needsAgeAttestation(User user) =>
    user.ageAttestedAt == null || user.status == 'pending';
