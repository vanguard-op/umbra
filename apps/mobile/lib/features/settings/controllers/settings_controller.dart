import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/api/api_models.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/telemetry/telemetry_event.dart';
import '../../../core/telemetry/telemetry_providers.dart';
import '../data/settings_models.dart';
import '../data/settings_providers.dart';
import '../data/voice_models.dart';

/// The composed Settings read (Screen 18).
///
/// The profile, notification preference, and passkey list load independently:
/// a failed section carries its own flag and leaves the others usable.
class SettingsData {
  const SettingsData({
    required this.user,
    required this.failed,
    required this.offline,
    required this.analyticsConsent,
    this.notification,
    this.notificationMissing = false,
    this.notificationFailed = false,
    this.notificationLoading = false,
    this.voice,
    this.voiceFailed = false,
    this.voiceLoading = false,
    this.passkeys,
    this.passkeysFailed = false,
    this.passkeysLoading = false,
    this.passkeysNextCursor,
    this.reports,
    this.reportsFailed = false,
    this.reportsLoading = false,
    this.threadNames = const {},
  });

  final User? user;
  final bool failed;
  final bool offline;
  final bool analyticsConsent;

  /// The last known preference, or the declared defaults when the owner has
  /// not saved one yet. Null only before the first read resolves.
  final NotificationPreference? notification;

  /// True when the server reported no saved preference and defaults apply.
  final bool notificationMissing;

  final bool notificationFailed;
  final bool notificationLoading;

  /// The owner's shadow voice, or the last known one while offline. Null only
  /// before the first read resolves (FEAT-013, Screen 18 Shadow voice).
  final VoiceSettings? voice;

  final bool voiceFailed;
  final bool voiceLoading;

  /// Registered passkeys. Null means the list has not resolved yet; an empty
  /// list is the declared Empty state.
  final List<PasskeyCredentialView>? passkeys;

  final bool passkeysFailed;
  final bool passkeysLoading;
  final String? passkeysNextCursor;

  /// The reports the viewer filed. Null means the list has not resolved yet;
  /// an empty list is the declared Empty state (Screen 18 Reports section).
  final List<ReportView>? reports;
  final bool reportsFailed;
  final bool reportsLoading;

  /// Display name per thread id, so a report row names its conversation.
  final Map<String, String> threadNames;

  SettingsData copyWith({
    User? user,
    bool? failed,
    bool? offline,
    bool? analyticsConsent,
    NotificationPreference? notification,
    bool? notificationMissing,
    bool? notificationFailed,
    bool? notificationLoading,
    VoiceSettings? voice,
    bool? voiceFailed,
    bool? voiceLoading,
    List<PasskeyCredentialView>? passkeys,
    bool? passkeysFailed,
    bool? passkeysLoading,
    String? passkeysNextCursor,
    List<ReportView>? reports,
    bool? reportsFailed,
    bool? reportsLoading,
    Map<String, String>? threadNames,
  }) {
    return SettingsData(
      user: user ?? this.user,
      failed: failed ?? this.failed,
      offline: offline ?? this.offline,
      analyticsConsent: analyticsConsent ?? this.analyticsConsent,
      notification: notification ?? this.notification,
      notificationMissing: notificationMissing ?? this.notificationMissing,
      notificationFailed: notificationFailed ?? this.notificationFailed,
      notificationLoading: notificationLoading ?? this.notificationLoading,
      voice: voice ?? this.voice,
      voiceFailed: voiceFailed ?? this.voiceFailed,
      voiceLoading: voiceLoading ?? this.voiceLoading,
      passkeys: passkeys ?? this.passkeys,
      passkeysFailed: passkeysFailed ?? this.passkeysFailed,
      passkeysLoading: passkeysLoading ?? this.passkeysLoading,
      passkeysNextCursor: passkeysNextCursor ?? this.passkeysNextCursor,
      reports: reports ?? this.reports,
      reportsFailed: reportsFailed ?? this.reportsFailed,
      reportsLoading: reportsLoading ?? this.reportsLoading,
      threadNames: threadNames ?? this.threadNames,
    );
  }
}

enum SettingsWriteStatus { success, failure }

class SettingsWriteResult {
  const SettingsWriteResult._(this.status, {this.failure});

  factory SettingsWriteResult.success() =>
      const SettingsWriteResult._(SettingsWriteStatus.success);

  factory SettingsWriteResult.failure(ApiFailure failure) =>
      SettingsWriteResult._(SettingsWriteStatus.failure, failure: failure);

  final SettingsWriteStatus status;
  final ApiFailure? failure;
}

/// Screen 18's profile, notification, device, analytics, and sign-out state.
///
/// The profile read refreshes the owner projection and caches it for the
/// Offline state; the notification and passkey reads resolve after the profile
/// so each section can show its own loading and error treatment without
/// blanking the screen (FEAT-001, FEAT-012, NFR-019).
class SettingsController extends AsyncNotifier<SettingsData> {
  @override
  Future<SettingsData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    final sessionUser = ref.watch(sessionStateProvider).value?.user;
    final cache = ref.read(settingsCacheProvider);

    final consent = await cache.readAnalyticsConsent() ?? false;
    ref.read(telemetryClientProvider).setConsent(consent);
    final cachedProfile = await cache.readProfile();
    final cachedNotification = await cache.readNotificationPreference();
    final cachedVoice = await cache.readVoice();
    final cachedPasskeys = await cache.readPasskeys();
    final cachedReports = await cache.readReports();
    final cachedThreadNames = await cache.readThreadNames();

    if (!online) {
      return SettingsData(
        user: cachedProfile ?? sessionUser,
        failed: false,
        offline: true,
        analyticsConsent: consent,
        notification: cachedNotification ?? NotificationPreference.defaults(),
        voice: cachedVoice,
        passkeys: cachedPasskeys,
        reports: cachedReports,
        threadNames: {
          for (final name in cachedThreadNames ?? const <ThreadNameView>[])
            name.id: name.name,
        },
      );
    }

    User? user;
    var failed = false;
    try {
      user = await ref.read(settingsApiProvider).currentUser();
      await cache.writeProfile(user);
    } on ApiException {
      failed = true;
    }

    final data = SettingsData(
      user: user ?? cachedProfile ?? sessionUser,
      failed: failed,
      offline: false,
      analyticsConsent: consent,
      notification: cachedNotification,
      notificationLoading: true,
      voice: cachedVoice,
      voiceLoading: true,
      passkeys: cachedPasskeys,
      passkeysLoading: true,
      reports: cachedReports,
      reportsLoading: true,
      threadNames: {
        for (final name in cachedThreadNames ?? const <ThreadNameView>[])
          name.id: name.name,
      },
    );

    // Let this initial data reach the screen before the independent section
    // reads update their own flags.
    unawaited(_loadSectionsAfterBuild());
    return data;
  }

  Future<void> _loadSectionsAfterBuild() async {
    await Future<void>.delayed(Duration.zero);
    if (!ref.mounted) {
      return;
    }
    await Future.wait([
      _loadNotification(),
      _loadVoice(),
      _loadPasskeys(),
      _loadReports(),
    ]);
  }

  void _update(SettingsData Function(SettingsData data) transform) {
    if (!ref.mounted) {
      return;
    }
    final current = state.value;
    if (current == null) {
      return;
    }
    state = AsyncData(transform(current));
  }

  Future<void> _loadNotification() async {
    final api = ref.read(settingsApiProvider);
    final cache = ref.read(settingsCacheProvider);
    try {
      final preference = await api.getNotificationPreference();
      if (preference == null) {
        final defaults = NotificationPreference.defaults();
        await cache.writeNotificationPreference(defaults);
        _update(
          (data) => data.copyWith(
            notification: defaults,
            notificationMissing: true,
            notificationFailed: false,
            notificationLoading: false,
          ),
        );
      } else {
        await cache.writeNotificationPreference(preference);
        _update(
          (data) => data.copyWith(
            notification: preference,
            notificationMissing: false,
            notificationFailed: false,
            notificationLoading: false,
          ),
        );
      }
    } on ApiException {
      _update(
        (data) =>
            data.copyWith(notificationFailed: true, notificationLoading: false),
      );
    }
  }

  Future<void> _loadVoice() async {
    final api = ref.read(settingsApiProvider);
    final cache = ref.read(settingsCacheProvider);
    try {
      final voice = await api.getShadowVoice();
      await cache.writeVoice(voice);
      _update(
        (data) => data.copyWith(
          voice: voice,
          voiceFailed: false,
          voiceLoading: false,
        ),
      );
    } on ApiException {
      _update((data) => data.copyWith(voiceFailed: true, voiceLoading: false));
    }
  }

  Future<void> _loadPasskeys() async {
    final api = ref.read(settingsApiProvider);
    final cache = ref.read(settingsCacheProvider);
    try {
      final page = await api.listPasskeys();
      await cache.writePasskeys(page.items);
      _update(
        (data) => data.copyWith(
          passkeys: page.items,
          passkeysNextCursor: page.nextCursor,
          passkeysFailed: false,
          passkeysLoading: false,
        ),
      );
    } on ApiException {
      _update(
        (data) => data.copyWith(passkeysFailed: true, passkeysLoading: false),
      );
    }
  }

  Future<void> _loadReports() async {
    final api = ref.read(settingsApiProvider);
    final cache = ref.read(settingsCacheProvider);
    try {
      final results = await Future.wait<Object?>([
        api.listReports(),
        api
            .listThreadNames()
            .then<ThreadNamePage?>((page) => page)
            .catchError((Object _) => null),
      ]);
      final page = results[0]! as ReportPage;
      final names = results[1] as ThreadNamePage?;
      await cache.writeReports(page.items);
      if (names != null) {
        await cache.writeThreadNames(names.items);
      }
      _update(
        (data) => data.copyWith(
          reports: page.items,
          reportsFailed: false,
          reportsLoading: false,
          threadNames: names == null
              ? data.threadNames
              : {for (final name in names.items) name.id: name.name},
        ),
      );
    } on ApiException {
      _update(
        (data) => data.copyWith(reportsFailed: true, reportsLoading: false),
      );
    }
  }

  /// Retries only the reports read, leaving the profile, notification, and
  /// device sections usable (Screen 18 Reports section Error).
  Future<void> retryReports() async {
    _update(
      (data) => data.copyWith(reportsLoading: true, reportsFailed: false),
    );
    await _loadReports();
  }

  /// Reloads the whole screen after a failed read (Screen 18 retry).
  Future<void> retry() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(build);
  }

  /// Retries only the notification read, leaving the rest of the screen intact.
  Future<void> retryNotification() async {
    _update(
      (data) =>
          data.copyWith(notificationLoading: true, notificationFailed: false),
    );
    await _loadNotification();
  }

  /// Retries only the shadow voice read, leaving the rest of the screen intact
  /// (Screen 18 Shadow voice section Error).
  Future<void> retryVoice() async {
    _update((data) => data.copyWith(voiceLoading: true, voiceFailed: false));
    await _loadVoice();
  }

  /// Retries only the passkey read, leaving the rest of the screen intact.
  Future<void> retryPasskeys() async {
    _update(
      (data) => data.copyWith(passkeysLoading: true, passkeysFailed: false),
    );
    await _loadPasskeys();
  }

  Future<SettingsWriteResult> saveProfile({
    required String displayName,
    required String locale,
    required String timeZone,
  }) async {
    try {
      final updated = await ref
          .read(settingsApiProvider)
          .updateProfile(
            displayName: displayName.trim(),
            locale: locale,
            timeZone: timeZone,
          );
      await ref.read(settingsCacheProvider).writeProfile(updated);
      await ref.read(sessionControllerProvider.notifier).updateUser(updated);
      _update((data) => data.copyWith(user: updated, failed: false));
      return SettingsWriteResult.success();
    } on ApiException catch (error) {
      return SettingsWriteResult.failure(error.failure);
    }
  }

  /// Saves the digest hour, channels, and quiet window (FEAT-012).
  Future<SettingsWriteResult> saveNotification(
    NotificationPreference preference,
  ) async {
    try {
      final saved = await ref
          .read(settingsApiProvider)
          .putNotificationPreference(
            digestHour: preference.digestHour,
            channels: preference.channels,
            quietStart: preference.quietStart,
            quietEnd: preference.quietEnd,
          );
      await ref.read(settingsCacheProvider).writeNotificationPreference(saved);
      _update(
        (data) => data.copyWith(
          notification: saved,
          notificationMissing: false,
          notificationFailed: false,
          notificationLoading: false,
        ),
      );
      return SettingsWriteResult.success();
    } on ApiException catch (error) {
      return SettingsWriteResult.failure(error.failure);
    }
  }

  /// Saves all four voice fields together (Screen 18 Save voice, FEAT-013).
  ///
  /// The saved values replace the section's choices so a later read and a
  /// later reply agree; a failed save leaves the owner's unsaved selection on
  /// screen. EVT-038 records the scope and the resulting preset, never the
  /// other three values.
  Future<SettingsWriteResult> saveVoice(VoiceSettings voice) async {
    try {
      final saved = await ref
          .read(settingsApiProvider)
          .updateShadowVoice(voice);
      await ref.read(settingsCacheProvider).writeVoice(saved);
      _update(
        (data) => data.copyWith(
          voice: saved,
          voiceFailed: false,
          voiceLoading: false,
        ),
      );
      ref
          .read(telemetryClientProvider)
          .track(
            TelemetryEvents.voiceUpdated,
            properties: {'scope': 'shadow', 'tone': saved.tone},
          );
      return SettingsWriteResult.success();
    } on ApiException catch (error) {
      return SettingsWriteResult.failure(error.failure);
    }
  }

  /// Asks for one sample reply in the selected voice (FEAT-013).
  ///
  /// A failed or unavailable generation returns null; the section then shows
  /// the written example FEAT-013 declares for that state.
  Future<VoicePreview?> previewVoice(VoiceSettings voice) async {
    try {
      return await ref.read(settingsApiProvider).previewVoice(voice);
    } on ApiException {
      return null;
    }
  }

  /// Removes one registered passkey and drops it from the cached list
  /// (FEAT-001, NFR-019).
  Future<SettingsWriteResult> removePasskey(String passkeyId) async {
    try {
      await ref.read(settingsApiProvider).removePasskey(passkeyId);
      final current = state.value;
      if (current != null) {
        final remaining = [
          for (final passkey
              in current.passkeys ?? const <PasskeyCredentialView>[])
            if (passkey.id != passkeyId) passkey,
        ];
        await ref.read(settingsCacheProvider).writePasskeys(remaining);
        _update(
          (data) => data.copyWith(passkeys: remaining, passkeysFailed: false),
        );
      }
      return SettingsWriteResult.success();
    } on ApiException catch (error) {
      return SettingsWriteResult.failure(error.failure);
    }
  }

  /// Ends the session. The local credential is cleared even when the server
  /// cannot be reached, so a shared device never keeps a usable login.
  Future<void> signOut() =>
      ref.read(sessionControllerProvider.notifier).signOut();
}

final settingsControllerProvider =
    AsyncNotifierProvider<SettingsController, SettingsData>(
      SettingsController.new,
      retry: (retryCount, error) => null,
    );
