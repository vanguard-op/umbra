import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/features/settings/data/settings_api.dart';
import 'package:umbra/features/settings/data/settings_cache.dart';
import 'package:umbra/features/settings/data/settings_models.dart';
import 'package:umbra/features/settings/data/voice_models.dart';

final settingsTestNow = DateTime.utc(2026, 12, 5, 12);

User settingsUser({
  String displayName = 'Dana Whitfield',
  String email = 'dana@example.com',
  String locale = 'en-US',
  String timeZone = 'Etc/UTC',
  String status = 'active',
}) {
  return User(
    id: 'user-1',
    displayName: displayName,
    email: email,
    locale: locale,
    timeZone: timeZone,
    role: 'user',
    ageAttestedAt: DateTime.utc(2026, 1, 11, 9),
    status: status,
    createdAt: DateTime.utc(2026, 1, 10, 9),
  );
}

NotificationPreference settingsPreference({
  int digestHour = 9,
  String channels = 'push',
  String? quietStart,
  String? quietEnd,
}) {
  return NotificationPreference(
    digestHour: digestHour,
    channels: channels,
    quietStart: quietStart,
    quietEnd: quietEnd,
  );
}

VoiceSettings settingsVoice({
  String tone = 'plain',
  String formality = 'neutral',
  String replyLength = 'balanced',
  String emojiUse = 'sparing',
}) => VoiceSettings(
  tone: tone,
  formality: formality,
  replyLength: replyLength,
  emojiUse: emojiUse,
);

ReportView settingsReport({
  String id = 'report-1',
  String? threadId = 'thread-1',
  String category = 'impersonation',
  String status = 'open',
  DateTime? createdAt,
  DateTime? resolvedAt,
}) {
  return ReportView(
    id: id,
    threadId: threadId,
    category: category,
    status: status,
    createdAt: createdAt ?? settingsTestNow.subtract(const Duration(days: 1)),
    resolvedAt: resolvedAt,
  );
}

ThreadNameView settingsThreadName({
  String id = 'thread-1',
  String name = 'Ravi Menon',
}) => ThreadNameView(id: id, name: name);

PasskeyCredentialView settingsPasskey({
  String id = 'passkey-1',
  String transports = 'internal hybrid',
  DateTime? createdAt,
  DateTime? lastUsedAt,
}) {
  final created = createdAt ?? DateTime.utc(2026, 2, 1, 9);
  return PasskeyCredentialView(
    id: id,
    transports: transports,
    createdAt: created,
    lastUsedAt: lastUsedAt ?? created,
  );
}

/// A scripted C-001 settings API with no network.
class FakeSettingsApi implements SettingsApi {
  FakeSettingsApi({
    User? user,
    this.readFailure,
    this.writeFailure,
    this.notification,
    this.notificationReadFailure,
    this.notificationWriteFailure,
    VoiceSettings? voice,
    this.voiceReadFailure,
    this.voiceWriteFailure,
    this.preview,
    this.previewFailure,
    List<PasskeyCredentialView>? passkeys,
    this.passkeysReadFailure,
    this.passkeysRemoveFailure,
    List<ReportView>? reports,
    List<ThreadNameView>? threadNames,
    this.reportsReadFailure,
    this.threadNamesReadFailure,
    this.deleteFailure,
  }) : user = user ?? settingsUser(),
       voice = voice ?? settingsVoice(),
       reports = reports ?? const [],
       threadNames = threadNames ?? const [],
       passkeys = passkeys ?? const [];

  User user;
  ApiFailure? readFailure;
  ApiFailure? writeFailure;

  NotificationPreference? notification;
  ApiFailure? notificationReadFailure;
  ApiFailure? notificationWriteFailure;

  VoiceSettings voice;
  ApiFailure? voiceReadFailure;
  ApiFailure? voiceWriteFailure;
  VoicePreview? preview;
  ApiFailure? previewFailure;
  int voiceReadCalls = 0;
  int voiceWriteCalls = 0;
  int previewCalls = 0;
  VoiceSettings? lastSavedVoice;
  VoiceSettings? lastPreviewVoice;

  List<PasskeyCredentialView> passkeys;
  ApiFailure? passkeysReadFailure;
  ApiFailure? passkeysRemoveFailure;

  List<ReportView> reports;
  List<ThreadNameView> threadNames;
  ApiFailure? reportsReadFailure;
  ApiFailure? threadNamesReadFailure;
  int reportReadCalls = 0;
  int threadNameReadCalls = 0;

  ApiFailure? deleteFailure;
  int deleteCalls = 0;

  int readCalls = 0;
  int writeCalls = 0;
  int notificationReadCalls = 0;
  int notificationWriteCalls = 0;
  int passkeyReadCalls = 0;
  int passkeyRemoveCalls = 0;
  String? lastDisplayName;
  String? lastLocale;
  String? lastTimeZone;
  NotificationPreference? lastSavedNotification;
  String? lastRemovedPasskeyId;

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

  @override
  Future<NotificationPreference?> getNotificationPreference() async {
    notificationReadCalls++;
    if (notificationReadFailure != null) {
      throw ApiException(notificationReadFailure!);
    }
    return notification;
  }

  @override
  Future<NotificationPreference> putNotificationPreference({
    required int digestHour,
    required String channels,
    String? quietStart,
    String? quietEnd,
  }) async {
    notificationWriteCalls++;
    final saved = NotificationPreference(
      digestHour: digestHour,
      channels: channels,
      quietStart: quietStart,
      quietEnd: quietEnd,
    );
    lastSavedNotification = saved;
    if (notificationWriteFailure != null) {
      throw ApiException(notificationWriteFailure!);
    }
    notification = saved;
    return saved;
  }

  @override
  Future<VoiceSettings> getShadowVoice() async {
    voiceReadCalls++;
    if (voiceReadFailure != null) {
      throw ApiException(voiceReadFailure!);
    }
    return voice;
  }

  @override
  Future<VoiceSettings> updateShadowVoice(VoiceSettings next) async {
    voiceWriteCalls++;
    lastSavedVoice = next;
    if (voiceWriteFailure != null) {
      throw ApiException(voiceWriteFailure!);
    }
    voice = next;
    return voice;
  }

  @override
  Future<VoicePreview> previewVoice(VoiceSettings voice) async {
    previewCalls++;
    lastPreviewVoice = voice;
    if (previewFailure != null) {
      throw ApiException(previewFailure!);
    }
    return preview ??
        const VoicePreview(text: 'Generated sample reply.', generated: true);
  }

  @override
  Future<PasskeyCredentialPage> listPasskeys({
    String? cursor,
    int? limit,
  }) async {
    passkeyReadCalls++;
    if (passkeysReadFailure != null) {
      throw ApiException(passkeysReadFailure!);
    }
    return PasskeyCredentialPage(items: List.of(passkeys));
  }

  @override
  Future<ReportPage> listReports({String? cursor, int limit = 100}) async {
    reportReadCalls++;
    if (reportsReadFailure != null) {
      throw ApiException(reportsReadFailure!);
    }
    return ReportPage(items: List.of(reports));
  }

  @override
  Future<ThreadNamePage> listThreadNames({int limit = 100}) async {
    threadNameReadCalls++;
    if (threadNamesReadFailure != null) {
      throw ApiException(threadNamesReadFailure!);
    }
    return ThreadNamePage(items: List.of(threadNames));
  }

  @override
  Future<void> deleteAccount() async {
    deleteCalls++;
    if (deleteFailure != null) {
      throw ApiException(deleteFailure!);
    }
  }

  @override
  Future<void> removePasskey(String passkeyId) async {
    passkeyRemoveCalls++;
    lastRemovedPasskeyId = passkeyId;
    if (passkeysRemoveFailure != null) {
      throw ApiException(passkeysRemoveFailure!);
    }
    passkeys = [
      for (final passkey in passkeys)
        if (passkey.id != passkeyId) passkey,
    ];
  }
}

/// An in-memory settings cache so a widget test never touches preferences.
class FakeSettingsCache implements SettingsCache {
  FakeSettingsCache({
    this.profile,
    this.consent,
    this.notification,
    this.voice,
    this.passkeys,
    this.reports,
    this.threadNames,
  });

  User? profile;
  bool? consent;
  NotificationPreference? notification;
  VoiceSettings? voice;
  List<PasskeyCredentialView>? passkeys;
  List<ReportView>? reports;
  List<ThreadNameView>? threadNames;
  int reportWrites = 0;
  int threadNameWrites = 0;
  int consentWrites = 0;
  int notificationWrites = 0;
  int passkeyWrites = 0;
  int accountDataClears = 0;

  @override
  Future<User?> readProfile() async => profile;

  @override
  Future<void> writeProfile(User user) async {
    profile = user;
  }

  @override
  Future<VoiceSettings?> readVoice() async => voice;

  @override
  Future<void> writeVoice(VoiceSettings next) async {
    voice = next;
  }

  @override
  Future<NotificationPreference?> readNotificationPreference() async =>
      notification;

  @override
  Future<void> writeNotificationPreference(
    NotificationPreference preference,
  ) async {
    notification = preference;
    notificationWrites++;
  }

  @override
  Future<List<PasskeyCredentialView>?> readPasskeys() async => passkeys;

  @override
  Future<void> writePasskeys(List<PasskeyCredentialView> passkeys) async {
    this.passkeys = List.of(passkeys);
    passkeyWrites++;
  }

  @override
  Future<List<ReportView>?> readReports() async => reports;

  @override
  Future<void> writeReports(List<ReportView> reports) async {
    this.reports = List.of(reports);
    reportWrites++;
  }

  @override
  Future<List<ThreadNameView>?> readThreadNames() async => threadNames;

  @override
  Future<void> writeThreadNames(List<ThreadNameView> names) async {
    threadNames = List.of(names);
    threadNameWrites++;
  }

  @override
  Future<bool?> readAnalyticsConsent() async => consent;

  @override
  Future<void> writeAnalyticsConsent(bool granted) async {
    consent = granted;
    consentWrites++;
  }

  @override
  Future<void> clearAccountData() async {
    profile = null;
    notification = null;
    voice = null;
    passkeys = null;
    reports = null;
    threadNames = null;
    accountDataClears++;
  }
}
