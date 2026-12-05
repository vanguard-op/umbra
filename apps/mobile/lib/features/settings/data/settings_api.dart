import '../../../core/api/api_client.dart';
import '../../../core/api/api_models.dart';

/// The Screen 18 Phase 1 slice of C-001: the owner profile read and the
/// display-name, locale, and time-zone update (FEAT-001, FEAT-012).
class SettingsApi {
  const SettingsApi(this._client);

  final ApiClient _client;

  /// Reads the signed-in owner (`GET /v1/users/me`, Screen 18).
  Future<User> currentUser() async {
    final decoded = await _client.getJson('/v1/users/me');
    return User.fromJson(decoded);
  }

  /// Saves the owner-controlled profile fields (`PATCH /v1/users/me`,
  /// Screen 18). Email, role, status, and attestation time stay server-owned.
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
}
