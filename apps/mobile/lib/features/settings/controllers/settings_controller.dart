import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/api/api_models.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/telemetry/telemetry_providers.dart';
import '../data/settings_providers.dart';

/// The composed Settings read (Screen 18 Phase 1 slice).
class SettingsData {
  const SettingsData({
    required this.user,
    required this.failed,
    required this.offline,
    required this.analyticsConsent,
  });

  final User? user;
  final bool failed;
  final bool offline;
  final bool analyticsConsent;

  SettingsData copyWith({
    User? user,
    bool? failed,
    bool? offline,
    bool? analyticsConsent,
  }) {
    return SettingsData(
      user: user ?? this.user,
      failed: failed ?? this.failed,
      offline: offline ?? this.offline,
      analyticsConsent: analyticsConsent ?? this.analyticsConsent,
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

/// Screen 18's profile read and write, the analytics preference, and sign-out.
///
/// The profile read refreshes the owner projection and caches it for the
/// Offline state; the write updates the shared session so the shell and the
/// home greeting reflect the new name immediately.
class SettingsController extends AsyncNotifier<SettingsData> {
  @override
  Future<SettingsData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    final sessionUser = ref.watch(sessionStateProvider).value?.user;
    final cache = ref.read(settingsCacheProvider);

    final consent = await cache.readAnalyticsConsent() ?? false;
    ref.read(telemetryClientProvider).setConsent(consent);

    if (!online) {
      final cached = await cache.readProfile();
      return SettingsData(
        user: cached ?? sessionUser,
        failed: false,
        offline: true,
        analyticsConsent: consent,
      );
    }

    try {
      final user = await ref.read(settingsApiProvider).currentUser();
      await cache.writeProfile(user);
      return SettingsData(
        user: user,
        failed: false,
        offline: false,
        analyticsConsent: consent,
      );
    } on ApiException {
      final cached = await cache.readProfile();
      return SettingsData(
        user: cached ?? sessionUser,
        failed: true,
        offline: false,
        analyticsConsent: consent,
      );
    }
  }

  /// Reloads the profile after a failed read (Screen 18 retry).
  Future<void> retry() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(build);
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
      final current = state.value;
      if (current != null) {
        state = AsyncData(current.copyWith(user: updated, failed: false));
      }
      return SettingsWriteResult.success();
    } on ApiException catch (error) {
      return SettingsWriteResult.failure(error.failure);
    }
  }

  /// Stores the local analytics choice and applies it to the shared client
  /// (`docs/Umbra/analytics.md` consent gating).
  Future<void> setAnalyticsConsent(bool granted) async {
    await ref.read(settingsCacheProvider).writeAnalyticsConsent(granted);
    ref.read(telemetryClientProvider).setConsent(granted);
    final current = state.value;
    if (current != null) {
      state = AsyncData(current.copyWith(analyticsConsent: granted));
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
