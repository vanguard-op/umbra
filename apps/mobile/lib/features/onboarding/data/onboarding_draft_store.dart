import 'package:shared_preferences/shared_preferences.dart';

import '../../../core/storage/preferences.dart';

/// The small onboarding values that survive a relaunch.
///
/// The one-time attestation token and email are held in memory only; they are
/// credentials or personal data and never enter preferences. The selected time
/// zone is cached locally so Profile Setup can restore it before the signed-in
/// owner is re-read; `PATCH /v1/users/me` is the durable C-001 copy
/// (`docs/Umbra/schema.md` User.timeZone).
abstract class OnboardingDraftStore {
  Future<String?> readTimeZone(String userId);

  Future<void> writeTimeZone(String userId, String timeZone);
}

class PreferencesOnboardingDraftStore implements OnboardingDraftStore {
  PreferencesOnboardingDraftStore({SharedPreferencesAsync? preferences})
    : _preferences = preferences ?? trySharedPreferences();

  static const _timeZonePrefix = 'umbra.onboarding.timeZone.';

  final SharedPreferencesAsync? _preferences;
  final Map<String, String> _fallback = {};

  @override
  Future<String?> readTimeZone(String userId) async {
    final key = '$_timeZonePrefix$userId';
    final preferences = _preferences;
    return preferences == null ? _fallback[key] : preferences.getString(key);
  }

  @override
  Future<void> writeTimeZone(String userId, String timeZone) async {
    final key = '$_timeZonePrefix$userId';
    final preferences = _preferences;
    if (preferences == null) {
      _fallback[key] = timeZone;
      return;
    }
    await preferences.setString(key, timeZone);
  }
}
