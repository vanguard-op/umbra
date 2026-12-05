import '../../../core/api/api_client.dart';
import '../../../core/api/api_models.dart';
import '../../../core/storage/cache_store.dart';

/// The cached reads and local preferences Screen 18 keeps while offline.
///
/// The profile snapshot is the owner's own projection. The analytics preference
/// is a local choice: it never leaves the device until an event is sent, and it
/// is the only consent source on this screen.
abstract class SettingsCache {
  Future<User?> readProfile();

  Future<void> writeProfile(User user);

  Future<bool?> readAnalyticsConsent();

  Future<void> writeAnalyticsConsent(bool granted);
}

class PreferencesSettingsCache implements SettingsCache {
  const PreferencesSettingsCache(this._store);

  static const _profileKey = 'settings.profile.v1';
  static const _consentKey = 'settings.analytics_consent.v1';

  final JsonCacheStore _store;

  @override
  Future<User?> readProfile() async {
    final cached = await _store.read(_profileKey);
    if (cached == null) {
      return null;
    }
    try {
      return User.fromJson(asObjectMap(cached.value));
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> writeProfile(User user) =>
      _store.write(_profileKey, user.toJson());

  @override
  Future<bool?> readAnalyticsConsent() async {
    final cached = await _store.read(_consentKey);
    final value = cached?.value;
    return value is bool ? value : null;
  }

  @override
  Future<void> writeAnalyticsConsent(bool granted) =>
      _store.write(_consentKey, granted);
}
