import '../../../core/api/api_client.dart';
import '../../../core/api/api_failure.dart';
import '../../../core/api/api_models.dart';
import 'settings_models.dart';
import 'voice_models.dart';

/// The Screen 18 slice of C-001: the owner profile, the notification
/// preference, and the owner's registered passkeys (FEAT-001, FEAT-012).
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

  /// Reads the owner's shadow voice (`GET /v1/shadows/me`, Screen 18).
  ///
  /// The shadow read carries the four voice fields C-001 revision 16 added, so
  /// the section seeds its choices from the owner's saved voice (FEAT-013).
  Future<VoiceSettings> getShadowVoice() async {
    final decoded = await _client.getJson('/v1/shadows/me');
    return _parseVoice(decoded);
  }

  /// Saves the four voice fields together (`PATCH /v1/shadows/me`, Screen 18).
  ///
  /// A saved change applies to later replies; messages already sent stay
  /// unchanged (FEAT-013).
  Future<VoiceSettings> updateShadowVoice(VoiceSettings voice) async {
    final decoded = await _client.patchJson(
      '/v1/shadows/me',
      body: voice.toJson(),
    );
    return _parseVoice(decoded);
  }

  /// Asks for one generated sample reply in the selected voice
  /// (`POST /v1/shadows/me/preview`, FEAT-013).
  ///
  /// C-001 revision 18 carries all four choices, so a generated preview follows
  /// the owner's unsaved selection. When nothing was generated the screen shows
  /// its own written sample and says so.
  Future<VoicePreview> previewVoice(VoiceSettings voice) async {
    final decoded = await _client.postJson(
      '/v1/shadows/me/preview',
      body: voice.toJson(),
    );
    try {
      return VoicePreview.fromJson(decoded);
    } on FormatException catch (error) {
      throw ApiException(MalformedResponseFailure(detail: error.message));
    }
  }

  /// Reads the owner's digest and quiet-hours preference
  /// (`GET /v1/notification-preference`).
  ///
  /// A 404 is the contract's "no preference saved" answer, so it returns null
  /// and the caller renders the declared defaults; every other failure is
  /// rethrown as its typed [ApiException].
  Future<NotificationPreference?> getNotificationPreference() async {
    try {
      final decoded = await _client.getJson('/v1/notification-preference');
      return _parsePreference(decoded);
    } on ApiException catch (error) {
      if (error.failure is NotFoundFailure) {
        return null;
      }
      rethrow;
    }
  }

  /// Creates or replaces the owner's preference
  /// (`PUT /v1/notification-preference`).
  Future<NotificationPreference> putNotificationPreference({
    required int digestHour,
    required String channels,
    String? quietStart,
    String? quietEnd,
  }) async {
    final decoded = await _client.send(
      method: 'PUT',
      path: '/v1/notification-preference',
      body: {
        'digestHour': digestHour,
        'channels': channels,
        'quietStart': ?quietStart,
        'quietEnd': ?quietEnd,
      },
    );
    return _parsePreference(asObjectMap(decoded));
  }

  /// Lists the owner's registered passkeys (`GET /v1/users/me/passkeys`).
  Future<PasskeyCredentialPage> listPasskeys({
    String? cursor,
    int? limit,
  }) async {
    final decoded = await _client.getJson(
      '/v1/users/me/passkeys',
      query: {'cursor': ?cursor, 'limit': ?limit?.toString()},
    );
    try {
      return PasskeyCredentialPage.fromJson(decoded);
    } on FormatException catch (error) {
      throw ApiException(MalformedResponseFailure(detail: error.message));
    }
  }

  /// Removes one registered passkey (`DELETE /v1/users/me/passkeys/{id}`).
  ///
  /// The contract answers 204 with no body; the client reports success by
  /// returning normally.
  Future<void> removePasskey(String passkeyId) {
    return _client.delete(
      '/v1/users/me/passkeys/${Uri.encodeComponent(passkeyId)}',
    );
  }

  /// Requests deletion of the signed-in owner's account
  /// (`DELETE /v1/users/me`, FEAT-015, Screen 24).
  ///
  /// The contract answers 202 once the request is accepted; passkey removal,
  /// session revocation, and the 30-day retention window are server-owned
  /// (NFR-031). The client ends its own session after this returns.
  Future<void> deleteAccount() => _client.delete('/v1/users/me');

  /// Lists the reports the viewer filed newest first (`GET /v1/reports`;
  /// Screen 18 Reports section, FEAT-010).
  Future<ReportPage> listReports({String? cursor, int limit = 100}) async {
    final decoded = await _client.getJson(
      '/v1/reports',
      query: {'limit': '$limit', 'cursor': ?cursor},
    );
    try {
      return ReportPage.fromJson(decoded);
    } on FormatException catch (error) {
      throw ApiException(MalformedResponseFailure(detail: error.message));
    }
  }

  /// Lists the owner's threads so a report row can name its conversation
  /// (`GET /v1/threads`; Screen 18 Report row).
  Future<ThreadNamePage> listThreadNames({int limit = 100}) async {
    final decoded = await _client.getJson(
      '/v1/threads',
      query: {'limit': '$limit'},
    );
    try {
      return ThreadNamePage.fromJson(decoded);
    } on FormatException catch (error) {
      throw ApiException(MalformedResponseFailure(detail: error.message));
    }
  }

  VoiceSettings _parseVoice(Map<String, Object?> decoded) {
    try {
      return VoiceSettings.fromJson(decoded);
    } on FormatException catch (error) {
      throw ApiException(MalformedResponseFailure(detail: error.message));
    }
  }

  NotificationPreference _parsePreference(Map<String, Object?> decoded) {
    try {
      return NotificationPreference.fromJson(decoded);
    } on FormatException catch (error) {
      throw ApiException(MalformedResponseFailure(detail: error.message));
    }
  }
}
