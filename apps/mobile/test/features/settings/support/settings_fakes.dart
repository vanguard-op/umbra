import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/features/settings/data/settings_api.dart';
import 'package:umbra/features/settings/data/settings_cache.dart';

final settingsTestNow = DateTime.utc(2026, 12, 5, 12);

User settingsUser({
  String displayName = 'Dana Whitfield',
  String email = 'dana@example.com',
  String locale = 'en-US',
  String timeZone = 'Etc/UTC',
}) {
  return User(
    id: 'user-1',
    displayName: displayName,
    email: email,
    locale: locale,
    timeZone: timeZone,
    role: 'user',
    ageAttestedAt: DateTime.utc(2026, 1, 11, 9),
    status: 'active',
    createdAt: DateTime.utc(2026, 1, 10, 9),
  );
}

/// A scripted C-001 settings API with no network.
class FakeSettingsApi implements SettingsApi {
  FakeSettingsApi({User? user, this.readFailure, this.writeFailure})
    : user = user ?? settingsUser();

  User user;
  ApiFailure? readFailure;
  ApiFailure? writeFailure;

  int readCalls = 0;
  int writeCalls = 0;
  String? lastDisplayName;
  String? lastLocale;
  String? lastTimeZone;

  @override
  Future<User> currentUser() async {
    readCalls++;
    if (readFailure != null) {
      throw ApiException(readFailure!);
    }
    return user;
  }

  @override
  Future<User> updateProfile({
    required String displayName,
    required String locale,
    required String timeZone,
  }) async {
    writeCalls++;
    lastDisplayName = displayName;
    lastLocale = locale;
    lastTimeZone = timeZone;
    if (writeFailure != null) {
      throw ApiException(writeFailure!);
    }
    user = user.copyWith(
      displayName: displayName,
      locale: locale,
      timeZone: timeZone,
    );
    return user;
  }
}

/// An in-memory settings cache so a widget test never touches preferences.
class FakeSettingsCache implements SettingsCache {
  FakeSettingsCache({this.profile, this.consent});

  User? profile;
  bool? consent;
  int consentWrites = 0;

  @override
  Future<User?> readProfile() async => profile;

  @override
  Future<void> writeProfile(User user) async {
    profile = user;
  }

  @override
  Future<bool?> readAnalyticsConsent() async => consent;

  @override
  Future<void> writeAnalyticsConsent(bool granted) async {
    consent = granted;
    consentWrites++;
  }
}
