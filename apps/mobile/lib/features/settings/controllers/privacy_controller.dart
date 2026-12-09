import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/api/api_models.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/telemetry/telemetry_event.dart';
import '../../../core/telemetry/telemetry_providers.dart';
import '../data/settings_providers.dart';

/// The composed Privacy and Data read (Screen 24, FEAT-015).
///
/// The account state is the only server read. A pending deletion is carried by
/// the owner projection's `deleted` status, so a surviving session still shows
/// the pending notice instead of offering a second request (NFR-031).
class PrivacyData {
  const PrivacyData({
    required this.user,
    required this.failed,
    required this.offline,
    required this.pendingDeletion,
    required this.analyticsConsent,
  });

  final User? user;
  final bool failed;
  final bool offline;

  /// The account is already out of use after an accepted deletion request.
  final bool pendingDeletion;

  /// The device-local analytics choice shown beneath the privacy actions.
  final bool analyticsConsent;

  PrivacyData copyWith({
    User? user,
    bool? failed,
    bool? offline,
    bool? pendingDeletion,
    bool? analyticsConsent,
  }) {
    return PrivacyData(
      user: user ?? this.user,
      failed: failed ?? this.failed,
      offline: offline ?? this.offline,
      pendingDeletion: pendingDeletion ?? this.pendingDeletion,
      analyticsConsent: analyticsConsent ?? this.analyticsConsent,
    );
  }
}

enum PrivacyDeleteStatus { success, failure }

class PrivacyDeleteResult {
  const PrivacyDeleteResult._(this.status, {this.failure});

  factory PrivacyDeleteResult.success() =>
      const PrivacyDeleteResult._(PrivacyDeleteStatus.success);

  factory PrivacyDeleteResult.failure(ApiFailure failure) =>
      PrivacyDeleteResult._(PrivacyDeleteStatus.failure, failure: failure);

  final PrivacyDeleteStatus status;
  final ApiFailure? failure;
}

/// Screen 24's account read, deletion request, and copy-request event
/// (FEAT-015, EVT-033, EVT-034, C-001 `deleteCurrentUser`).
class PrivacyController extends AsyncNotifier<PrivacyData> {
  @override
  Future<PrivacyData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    final sessionUser = ref.watch(sessionStateProvider).value?.user;
    final cache = ref.read(settingsCacheProvider);

    final consent = await cache.readAnalyticsConsent() ?? false;
    ref.read(telemetryClientProvider).setConsent(consent);
    final cachedProfile = await cache.readProfile();

    if (!online) {
      final user = cachedProfile ?? sessionUser;
      return PrivacyData(
        user: user,
        failed: false,
        offline: true,
        pendingDeletion: user?.status == 'deleted',
        analyticsConsent: consent,
      );
    }

    try {
      final user = await ref.read(settingsApiProvider).currentUser();
      await cache.writeProfile(user);
      return PrivacyData(
        user: user,
        failed: false,
        offline: false,
        pendingDeletion: user.status == 'deleted',
        analyticsConsent: consent,
      );
    } on ApiException {
      final user = cachedProfile ?? sessionUser;
      return PrivacyData(
        user: user,
        failed: true,
        offline: false,
        pendingDeletion: user?.status == 'deleted',
        analyticsConsent: consent,
      );
    }
  }

  /// Reloads the account state after a failed read (Screen 24 Error state).
  Future<void> retry() async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(build);
  }

  /// Records that the owner chose Request a copy (EVT-033).
  ///
  /// The request itself is an email to the privacy contact; the event carries
  /// no address or account detail.
  void requestDataCopy() {
    ref.read(telemetryClientProvider).track(TelemetryEvents.dataCopyRequested);
  }

  /// Accepts the deletion request through C-001 and empties the local account
  /// snapshots. Passkey removal and session revocation are server-owned
  /// (FEAT-015, NFR-031).
  Future<PrivacyDeleteResult> deleteAccount() async {
    if (ref.read(isOnlineProvider) == false) {
      return PrivacyDeleteResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      await ref.read(settingsApiProvider).deleteAccount();
      await ref.read(settingsCacheProvider).clearAccountData();
      // EVT-034 marks the accepted request, without any account identifier.
      ref
          .read(telemetryClientProvider)
          .track(TelemetryEvents.accountDeletionRequested);
      if (ref.mounted) {
        final current = state.value;
        if (current != null) {
          state = AsyncData(
            current.copyWith(pendingDeletion: true, failed: false),
          );
        }
      }
      return PrivacyDeleteResult.success();
    } on ApiException catch (error) {
      return PrivacyDeleteResult.failure(error.failure);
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

  /// Ends the session after an accepted deletion (FEAT-015, Screen 24 Pending
  /// deletion). The server has already revoked every session; the local
  /// credential is cleared even if the revocation call cannot complete.
  Future<void> endSession() =>
      ref.read(sessionControllerProvider.notifier).signOut();
}

final privacyControllerProvider =
    AsyncNotifierProvider<PrivacyController, PrivacyData>(
      PrivacyController.new,
      retry: (retryCount, error) => null,
    );
