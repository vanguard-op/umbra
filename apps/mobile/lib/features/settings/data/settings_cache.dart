import '../../../core/api/api_client.dart';
import '../../../core/api/api_models.dart';
import '../../../core/storage/cache_store.dart';
import 'settings_models.dart';
import 'voice_models.dart';

/// The cached reads and local preferences Screen 18 keeps while offline.
///
/// The profile snapshot is the owner's own projection, the notification
/// preference is the last saved digest and quiet-hours choice, and the passkey
/// list is a read-only snapshot of the registered devices. The analytics
/// preference is a local choice: it never leaves the device until an event is
/// sent, and it is the only consent source on this screen.
abstract class SettingsCache {
  Future<User?> readProfile();

  Future<void> writeProfile(User user);

  Future<VoiceSettings?> readVoice();

  Future<void> writeVoice(VoiceSettings voice);

  Future<NotificationPreference?> readNotificationPreference();

  Future<void> writeNotificationPreference(NotificationPreference preference);

  Future<List<PasskeyCredentialView>?> readPasskeys();

  Future<void> writePasskeys(List<PasskeyCredentialView> passkeys);

  Future<List<ReportView>?> readReports();

  Future<void> writeReports(List<ReportView> reports);

  Future<List<ThreadNameView>?> readThreadNames();

  Future<void> writeThreadNames(List<ThreadNameView> names);

  Future<bool?> readAnalyticsConsent();

  Future<void> writeAnalyticsConsent(bool granted);

  /// Drops the account snapshots after an accepted deletion request
  /// (FEAT-015, NFR-031), keeping only the device-local analytics choice.
  Future<void> clearAccountData();
}

class PreferencesSettingsCache implements SettingsCache {
  const PreferencesSettingsCache(this._store);

  static const _profileKey = 'settings.profile.v1';
  static const _voiceKey = 'settings.voice.v1';
  static const _notificationKey = 'settings.notification.v1';
  static const _passkeysKey = 'settings.passkeys.v1';
  static const _reportsKey = 'settings.reports.v1';
  static const _threadNamesKey = 'settings.report_threads.v1';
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
  Future<VoiceSettings?> readVoice() async {
    final cached = await _store.read(_voiceKey);
    if (cached == null || cached.value is! Map) {
      return null;
    }
    try {
      return VoiceSettings.fromJson(asObjectMap(cached.value));
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> writeVoice(VoiceSettings voice) =>
      _store.write(_voiceKey, voice.toJson());

  @override
  Future<NotificationPreference?> readNotificationPreference() async {
    final cached = await _store.read(_notificationKey);
    if (cached == null) {
      return null;
    }
    try {
      return NotificationPreference.fromJson(asObjectMap(cached.value));
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> writeNotificationPreference(NotificationPreference preference) =>
      _store.write(_notificationKey, preference.toJson());

  @override
  Future<List<PasskeyCredentialView>?> readPasskeys() async {
    final cached = await _store.read(_passkeysKey);
    if (cached == null) {
      return null;
    }
    try {
      final decoded = asObjectList(cached.value);
      return [
        for (final item in decoded)
          PasskeyCredentialView.fromJson(asObjectMap(item)),
      ];
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> writePasskeys(List<PasskeyCredentialView> passkeys) => _store
      .write(_passkeysKey, [for (final passkey in passkeys) passkey.toJson()]);

  @override
  Future<List<ReportView>?> readReports() async {
    final cached = await _store.read(_reportsKey);
    if (cached == null) {
      return null;
    }
    try {
      final decoded = asObjectList(cached.value);
      return [
        for (final item in decoded) ReportView.fromJson(asObjectMap(item)),
      ];
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> writeReports(List<ReportView> reports) => _store.write(
    _reportsKey,
    [for (final report in reports) report.toJson()],
  );

  @override
  Future<List<ThreadNameView>?> readThreadNames() async {
    final cached = await _store.read(_threadNamesKey);
    if (cached == null) {
      return null;
    }
    try {
      final decoded = asObjectList(cached.value);
      return [
        for (final item in decoded) ThreadNameView.fromJson(asObjectMap(item)),
      ];
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> writeThreadNames(List<ThreadNameView> names) =>
      _store.write(_threadNamesKey, [for (final name in names) name.toJson()]);

  @override
  Future<bool?> readAnalyticsConsent() async {
    final cached = await _store.read(_consentKey);
    final value = cached?.value;
    return value is bool ? value : null;
  }

  @override
  Future<void> writeAnalyticsConsent(bool granted) =>
      _store.write(_consentKey, granted);

  @override
  Future<void> clearAccountData() async {
    await _store.remove(_profileKey);
    await _store.remove(_notificationKey);
    await _store.remove(_voiceKey);
    await _store.remove(_passkeysKey);
    await _store.remove(_reportsKey);
    await _store.remove(_threadNamesKey);
  }
}
