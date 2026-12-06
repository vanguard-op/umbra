import 'package:passkeys/authenticator.dart';
import 'package:passkeys/types.dart';

/// The platform WebAuthn seam onboarding uses (FEAT-001, NFR-013).
///
/// It returns the credential JSON C-001 expects, so controllers never depend
/// on the plugin's request or response types and widget tests can supply a
/// deterministic fake.
abstract class OnboardingPasskeyAuthenticator {
  /// Creates a passkey from a WebAuthn creation challenge.
  Future<Map<String, Object?>> createCredential(Map<String, Object?> publicKey);

  /// Signs a WebAuthn assertion challenge with an existing passkey.
  Future<Map<String, Object?>> getAssertion(Map<String, Object?> publicKey);
}

/// The device became unable to offer passkeys, so the screen must fall back to
/// the one-time email code (FEAT-001 alternate path B).
class PasskeyUnavailable implements Exception {
  const PasskeyUnavailable();
}

/// The visitor dismissed the platform passkey sheet.
class PasskeyCancelled implements Exception {
  const PasskeyCancelled();
}

/// Any other authenticator failure; the controller reports it as a retryable
/// error rather than exposing a platform exception to the UI.
class PasskeyFailure implements Exception {
  const PasskeyFailure(this.cause);

  final Object cause;

  @override
  String toString() => 'PasskeyFailure($cause)';
}

/// The passkeys plugin implementation of [OnboardingPasskeyAuthenticator].
class DevicePasskeyAuthenticator implements OnboardingPasskeyAuthenticator {
  DevicePasskeyAuthenticator({PasskeyAuthenticator? authenticator})
    : _authenticator = authenticator ?? PasskeyAuthenticator();

  final PasskeyAuthenticator _authenticator;

  @override
  Future<Map<String, Object?>> createCredential(
    Map<String, Object?> publicKey,
  ) async {
    try {
      final request = RegisterRequestType.fromJson(_json(publicKey));
      final response = await _authenticator.register(request);
      final json = response.toJson();
      // C-001's verifier reads the attested transports from the credential
      // object; the plugin also nests them under `response`. Carry them both
      // so the device list can show the authenticator transports (FEAT-001).
      final nested = json['response'];
      if (nested is Map && nested['transports'] is List) {
        json['transports'] = nested['transports'];
      }
      return _asObjectMap(json);
    } on AuthenticatorException catch (error) {
      throw _map(error);
    } on FormatException catch (error) {
      throw PasskeyFailure(error);
    }
  }

  @override
  Future<Map<String, Object?>> getAssertion(
    Map<String, Object?> publicKey,
  ) async {
    try {
      final request = AuthenticateRequestType.fromJson(_json(publicKey));
      final response = await _authenticator.authenticate(request);
      return _asObjectMap(response.toJson());
    } on AuthenticatorException catch (error) {
      throw _map(error);
    } on FormatException catch (error) {
      throw PasskeyFailure(error);
    }
  }

  Exception _map(AuthenticatorException error) {
    return switch (error) {
      PasskeyAuthCancelledException() => const PasskeyCancelled(),
      PasskeyUnsupportedException() ||
      DeviceNotSupportedException() ||
      NoCreateOptionException() ||
      NoCredentialsAvailableException() ||
      MissingGoogleSignInException() ||
      SyncAccountNotAvailableException() ||
      DomainNotAssociatedException() ||
      TimeoutException() ||
      UnhandledAuthenticatorException() => const PasskeyUnavailable(),
      _ => PasskeyFailure(error),
    };
  }

  static Map<String, dynamic> _json(Map<String, Object?> value) {
    return value.map((key, entry) => MapEntry(key, entry));
  }

  static Map<String, Object?> _asObjectMap(Map<String, dynamic> value) {
    return value.map((key, entry) => MapEntry(key, entry));
  }
}
