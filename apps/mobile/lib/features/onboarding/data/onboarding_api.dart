import '../../../core/api/api_client.dart';
import '../../../core/api/api_models.dart';
import 'onboarding_models.dart';

/// The onboarding slice of C-001: age attestation, passkey and email-code
/// account creation, the owner profile, and the shadow introduction
/// (Screens 1-5, FEAT-001, FEAT-013).
///
/// Every call goes through [ApiClient] so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place.
class OnboardingApi {
  const OnboardingApi(this._client);

  final ApiClient _client;

  /// Records the adult statement and returns the single-use registration token
  /// (`POST /v1/auth/age-attestations`, Screen 2).
  Future<AgeAttestation> attestAge({required bool isAdult}) async {
    final decoded = await _client.postJson(
      '/v1/auth/age-attestations',
      body: {'isAdult': isAdult},
      authenticated: true,
    );
    return AgeAttestation.fromJson(decoded);
  }

  /// Starts passkey account creation (`POST /v1/auth/registration-options`).
  Future<AuthChallenge> registrationOptions(String email) async {
    final decoded = await _client.postJson(
      '/v1/auth/registration-options',
      body: {'email': email},
      authenticated: false,
    );
    return AuthChallenge.fromJson(decoded);
  }

  /// Creates the account and returns its bearer session
  /// (`POST /v1/auth/registrations`, Screen 3).
  Future<Session> register({
    required String email,
    required String attestationToken,
    required String challengeId,
    required Map<String, Object?> credential,
  }) async {
    final decoded = await _client.postJson(
      '/v1/auth/registrations',
      body: {
        'email': email,
        'attestationToken': attestationToken,
        'challengeId': challengeId,
        'credential': credential,
      },
      authenticated: false,
    );
    return Session.fromJson(decoded);
  }

  /// Starts passkey sign-in (`POST /v1/auth/sign-in-options`).
  Future<AuthChallenge> signInOptions(String email) async {
    final decoded = await _client.postJson(
      '/v1/auth/sign-in-options',
      body: {'email': email},
      authenticated: false,
    );
    return AuthChallenge.fromJson(decoded);
  }

  /// Exchanges a passkey assertion for a session (`POST /v1/auth/sessions`).
  Future<Session> createPasskeySession({
    required String challengeId,
    required Map<String, Object?> credential,
  }) async {
    final decoded = await _client.postJson(
      '/v1/auth/sessions',
      body: {'challengeId': challengeId, 'credential': credential},
      authenticated: false,
    );
    return Session.fromJson(decoded);
  }

  /// Sends a one-time email code (`POST /v1/auth/email-codes`, Screen 3
  /// fallback). The response is deliberately empty.
  Future<void> sendEmailCode({
    required String email,
    required String purpose,
  }) async {
    await _client.send(
      method: 'POST',
      path: '/v1/auth/email-codes',
      body: {'email': email, 'purpose': purpose},
      authenticated: false,
    );
  }

  /// Completes sign-in or registration with an email code
  /// (`POST /v1/auth/email-code-sessions`).
  Future<Session> createEmailCodeSession({
    required String email,
    required String code,
    String? attestationToken,
  }) async {
    final decoded = await _client.postJson(
      '/v1/auth/email-code-sessions',
      body: {
        'email': email,
        'code': code,
        'attestationToken': ?attestationToken,
      },
      authenticated: false,
    );
    return Session.fromJson(decoded);
  }

  /// Reads the signed-in owner after an attestation activates a pending
  /// account (`GET /v1/users/me`).
  Future<User> currentUser() async {
    final decoded = await _client.getJson('/v1/users/me');
    return User.fromJson(decoded);
  }

  /// Saves the owner-controlled profile fields (`PATCH /v1/users/me`,
  /// Screen 4). Email, role, status, and attestation time stay server-owned.
  Future<User> updateProfile({
    required String displayName,
    required String locale,
    required String timeZone,
  }) async {
    final decoded = await _client.patchJson(
      '/v1/users/me',
      body: {
        'displayName': displayName,
        'locale': locale,
        'timeZone': timeZone,
      },
    );
    return User.fromJson(decoded);
  }

  /// Uploads or replaces the owner photo (`POST`/`PUT /v1/users/me/photo`,
  /// Screen 4, NFR-038).
  Future<User> uploadProfilePhoto({
    required List<int> bytes,
    required String filename,
    required String contentType,
    required bool replace,
  }) async {
    final decoded = replace
        ? await _client.putMultipartJson(
            '/v1/users/me/photo',
            field: 'photo',
            bytes: bytes,
            filename: filename,
            contentType: contentType,
          )
        : await _client.postMultipartJson(
            '/v1/users/me/photo',
            field: 'photo',
            bytes: bytes,
            filename: filename,
            contentType: contentType,
          );
    return User.fromJson(decoded);
  }

  /// Reads the owner's shadow (`GET /v1/shadows/me`, Screen 5).
  Future<Shadow> currentShadow() async {
    final decoded = await _client.getJson('/v1/shadows/me');
    return Shadow.fromJson(decoded);
  }

  /// Names the shadow and chooses its tone (`PATCH /v1/shadows/me`).
  Future<Shadow> updateShadow({
    required String name,
    required String tone,
  }) async {
    final decoded = await _client.patchJson(
      '/v1/shadows/me',
      body: {'name': name, 'tone': tone},
    );
    return Shadow.fromJson(decoded);
  }

  /// Returns a sample reply in the chosen tone (`POST /v1/shadows/me/preview`,
  /// FEAT-013). `generated` is false when the sample is a fixed example.
  Future<ShadowPreview> previewShadow(String tone) async {
    final decoded = await _client.postJson(
      '/v1/shadows/me/preview',
      body: {'tone': tone},
    );
    return ShadowPreview.fromJson(decoded);
  }
}
