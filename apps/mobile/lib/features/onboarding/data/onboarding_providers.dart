import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api/api_models.dart';
import '../../../core/session/session_providers.dart';
import '../data/onboarding_api.dart';
import '../data/onboarding_draft_store.dart';
import '../data/passkey_authenticator.dart';
import '../data/photo_picker.dart';
import '../data/time_zone_service.dart';

final onboardingApiProvider = Provider<OnboardingApi>(
  (ref) => OnboardingApi(ref.watch(apiClientProvider)),
);

final onboardingPasskeyProvider = Provider<OnboardingPasskeyAuthenticator>(
  (ref) => DevicePasskeyAuthenticator(),
);

final profilePhotoPickerProvider = Provider<ProfilePhotoPicker>(
  (ref) => DeviceProfilePhotoPicker(),
);

final timeZoneServiceProvider = Provider<TimeZoneService>(
  (ref) => DeviceTimeZoneService(),
);

final onboardingDraftStoreProvider = Provider<OnboardingDraftStore>(
  (ref) => PreferencesOnboardingDraftStore(),
);

/// The session operations onboarding performs, kept behind one seam so widget
/// tests never build the secure store or issue a network request.
class OnboardingSession {
  OnboardingSession(this._ref);

  final Ref _ref;

  User? get user => _ref.read(sessionStateProvider).value?.user;

  bool get isSignedIn => user != null;

  Future<void> signIn(Session session) =>
      _ref.read(sessionControllerProvider.notifier).signIn(session);

  Future<void> updateUser(User user) =>
      _ref.read(sessionControllerProvider.notifier).updateUser(user);

  Future<void> signOut() =>
      _ref.read(sessionControllerProvider.notifier).signOut();
}

final onboardingSessionProvider = Provider<OnboardingSession>((ref) {
  // Subscribe to the session projection so a screen watching this port
  // rebuilds when sign-in, an attestation refresh, or sign-out changes it.
  ref.watch(sessionStateProvider);
  return OnboardingSession(ref);
});
