import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/features/onboarding/data/onboarding_api.dart';
import 'package:umbra/features/onboarding/data/onboarding_draft_store.dart';
import 'package:umbra/features/onboarding/data/onboarding_models.dart';
import 'package:umbra/features/onboarding/data/onboarding_providers.dart';
import 'package:umbra/features/onboarding/data/passkey_authenticator.dart';
import 'package:umbra/features/onboarding/data/photo_picker.dart';
import 'package:umbra/features/onboarding/data/time_zone_service.dart';
import 'package:umbra/features/onboarding/feature.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../../core/support/fakes.dart';

final testAttestation = AgeAttestation(
  attestationToken: 'attestation-1',
  expiresAt: DateTime.utc(2027, 1, 11, 9, 10),
);

final testChallenge = AuthChallenge(
  challengeId: 'challenge-1',
  publicKey: const {
    'challenge': 'Y2hhbGxlbmdl',
    'rp': {'name': 'Umbra', 'id': 'localhost'},
    'user': {
      'id': 'dXNlci0x',
      'name': 'ama@example.com',
      'displayName': 'ama@example.com',
    },
    'pubKeyCredParams': [
      {'type': 'public-key', 'alg': -7},
    ],
  },
  expiresAt: DateTime.utc(2027, 1, 11, 9, 10),
);

final testShadow = Shadow(
  id: 'shadow-1',
  userId: 'user-1',
  name: 'Your shadow',
  tone: 'plain',
  status: 'active',
  modelVersion: 'test-model',
  createdAt: DateTime.utc(2027, 1, 10, 9),
);

Session sessionFor(User user) => Session(
  accessToken: 'access-1',
  refreshToken: 'refresh-1',
  expiresIn: 1800,
  user: user,
);

class FakeOnboardingApi implements OnboardingApi {
  AgeAttestation? ageResponse = testAttestation;
  Object? ageError;

  AuthChallenge challenge = testChallenge;
  Object? registrationOptionsError;
  Object? registerError;
  Object? signInOptionsError;
  Object? passkeySessionError;
  Object? sendCodeError;
  Object? emailCodeSessionError;
  Object? currentUserError;
  Object? updateProfileError;
  Object? uploadPhotoError;
  Object? currentShadowError;
  Object? updateShadowError;
  Object? previewError;

  Completer<AgeAttestation>? ageGate;
  Completer<Session>? registerGate;
  Completer<void>? sendCodeGate;
  Completer<User>? updateProfileGate;
  Completer<User>? uploadPhotoGate;
  Completer<ShadowPreview>? previewGate;
  Completer<Shadow>? updateShadowGate;

  User user = testUser();
  User? updatedUser;
  Shadow shadow = testShadow;
  ShadowPreview preview = const ShadowPreview(
    text: 'I can make that work. I\'ll check the details with you first.',
    generated: false,
  );

  int attestCalls = 0;
  int registrationOptionsCalls = 0;
  int registerCalls = 0;
  int signInOptionsCalls = 0;
  int passkeySessionCalls = 0;
  int sendCodeCalls = 0;
  String? lastCodePurpose;
  int emailCodeSessionCalls = 0;
  int currentUserCalls = 0;
  int updateProfileCalls = 0;
  int uploadPhotoCalls = 0;
  bool? lastReplacePhoto;
  int currentShadowCalls = 0;
  int updateShadowCalls = 0;
  int previewCalls = 0;

  Map<String, Object?>? lastRegisterBody;
  Map<String, Object?>? lastCredential;
  String? lastEmail;
  String? lastCode;
  String? lastAttestationToken;
  String? lastDisplayName;
  String? lastLocale;
  String? lastTimeZone;
  PickedProfilePhoto? lastPhoto;
  String? lastTone;
  String? lastShadowName;

  @override
  Future<AgeAttestation> attestAge({required bool isAdult}) async {
    attestCalls++;
    if (ageGate != null) {
      return ageGate!.future;
    }
    if (ageError != null) {
      throw ageError!;
    }
    return ageResponse!;
  }

  @override
  Future<AuthChallenge> registrationOptions(String email) async {
    registrationOptionsCalls++;
    lastEmail = email;
    if (registrationOptionsError != null) {
      throw registrationOptionsError!;
    }
    return challenge;
  }

  @override
  Future<Session> register({
    required String email,
    required String attestationToken,
    required String challengeId,
    required Map<String, Object?> credential,
  }) async {
    registerCalls++;
    lastEmail = email;
    lastAttestationToken = attestationToken;
    lastCredential = credential;
    lastRegisterBody = {
      'email': email,
      'attestationToken': attestationToken,
      'challengeId': challengeId,
      'credential': credential,
    };
    if (registerGate != null) {
      return registerGate!.future;
    }
    if (registerError != null) {
      throw registerError!;
    }
    return sessionFor(user);
  }

  @override
  Future<AuthChallenge> signInOptions(String email) async {
    signInOptionsCalls++;
    lastEmail = email;
    if (signInOptionsError != null) {
      throw signInOptionsError!;
    }
    return challenge;
  }

  @override
  Future<Session> createPasskeySession({
    required String challengeId,
    required Map<String, Object?> credential,
  }) async {
    passkeySessionCalls++;
    lastCredential = credential;
    if (passkeySessionError != null) {
      throw passkeySessionError!;
    }
    return sessionFor(user);
  }

  @override
  Future<void> sendEmailCode({
    required String email,
    required String purpose,
  }) async {
    sendCodeCalls++;
    lastEmail = email;
    lastCodePurpose = purpose;
    if (sendCodeGate != null) {
      return sendCodeGate!.future;
    }
    if (sendCodeError != null) {
      throw sendCodeError!;
    }
  }

  @override
  Future<Session> createEmailCodeSession({
    required String email,
    required String code,
    String? attestationToken,
  }) async {
    emailCodeSessionCalls++;
    lastEmail = email;
    lastCode = code;
    lastAttestationToken = attestationToken;
    if (emailCodeSessionError != null) {
      throw emailCodeSessionError!;
    }
    return sessionFor(user);
  }

  @override
  Future<User> currentUser() async {
    currentUserCalls++;
    if (currentUserError != null) {
      throw currentUserError!;
    }
    return user;
  }

  @override
  Future<User> updateProfile({
    required String displayName,
    required String locale,
    required String timeZone,
  }) async {
    updateProfileCalls++;
    lastDisplayName = displayName;
    lastLocale = locale;
    lastTimeZone = timeZone;
    if (updateProfileGate != null) {
      return updateProfileGate!.future;
    }
    if (updateProfileError != null) {
      throw updateProfileError!;
    }
    updatedUser = user.copyWith(
      displayName: displayName,
      locale: locale,
      timeZone: timeZone,
    );
    return updatedUser!;
  }

  @override
  Future<User> uploadProfilePhoto({
    required List<int> bytes,
    required String filename,
    required String contentType,
    required bool replace,
  }) async {
    uploadPhotoCalls++;
    lastReplacePhoto = replace;
    if (uploadPhotoGate != null) {
      return uploadPhotoGate!.future;
    }
    if (uploadPhotoError != null) {
      throw uploadPhotoError!;
    }
    updatedUser = user.copyWith(photoUrl: '/v1/users/me/photo');
    return updatedUser!;
  }

  @override
  Future<Shadow> currentShadow() async {
    currentShadowCalls++;
    if (currentShadowError != null) {
      throw currentShadowError!;
    }
    return shadow;
  }

  @override
  Future<Shadow> updateShadow({
    required String name,
    required String tone,
  }) async {
    updateShadowCalls++;
    lastShadowName = name;
    lastTone = tone;
    if (updateShadowGate != null) {
      return updateShadowGate!.future;
    }
    if (updateShadowError != null) {
      throw updateShadowError!;
    }
    shadow = shadow.copyWith(name: name, tone: tone);
    return shadow;
  }

  @override
  Future<ShadowPreview> previewShadow(String tone) async {
    previewCalls++;
    lastTone = tone;
    if (previewGate != null) {
      return previewGate!.future;
    }
    if (previewError != null) {
      throw previewError!;
    }
    return preview;
  }
}

class FakePasskeyAuthenticator implements OnboardingPasskeyAuthenticator {
  bool unavailable = false;
  bool cancelled = false;
  Object? failure;
  int createCalls = 0;
  int assertionCalls = 0;
  Map<String, Object?>? lastChallenge;

  @override
  Future<Map<String, Object?>> createCredential(
    Map<String, Object?> publicKey,
  ) async {
    createCalls++;
    lastChallenge = publicKey;
    if (failure != null) {
      throw failure!;
    }
    if (unavailable) {
      throw const PasskeyUnavailable();
    }
    if (cancelled) {
      throw const PasskeyCancelled();
    }
    return _credential();
  }

  @override
  Future<Map<String, Object?>> getAssertion(
    Map<String, Object?> publicKey,
  ) async {
    assertionCalls++;
    lastChallenge = publicKey;
    if (failure != null) {
      throw failure!;
    }
    if (unavailable) {
      throw const PasskeyUnavailable();
    }
    if (cancelled) {
      throw const PasskeyCancelled();
    }
    return _credential();
  }

  Map<String, Object?> _credential() {
    return const {
      'id': 'credential-1',
      'rawId': 'credential-1',
      'type': 'public-key',
      'response': {
        'clientDataJSON': 'client-data',
        'attestationObject': 'attestation',
      },
    };
  }
}

class FakeProfilePhotoPicker implements ProfilePhotoPicker {
  Object? error;
  PickedProfilePhoto? photo;
  int pickCalls = 0;

  @override
  Future<PickedProfilePhoto?> pick() async {
    pickCalls++;
    if (error != null) {
      throw error!;
    }
    return photo ??
        PickedProfilePhoto(
          bytes: Uint8List.fromList(
            base64Decode(
              'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4'
              '2mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
            ),
          ),
          filename: 'photo.png',
          contentType: 'image/png',
        );
  }
}

class FakeTimeZoneService implements TimeZoneService {
  String? deviceZone = 'Europe/Berlin';
  List<String> available = const [
    'Etc/UTC',
    'Europe/Berlin',
    'America/New_York',
  ];

  @override
  Future<String?> deviceTimeZone() async => deviceZone;

  @override
  List<String> zones() => available;
}

class FakeOnboardingSession implements OnboardingSession {
  FakeOnboardingSession({this.user});

  @override
  User? user;
  final List<Session> signedIn = [];
  int updateCalls = 0;
  int signOutCalls = 0;

  @override
  bool get isSignedIn => user != null;

  @override
  Future<void> signIn(Session session) async {
    signedIn.add(session);
    user = session.user;
  }

  @override
  Future<void> updateUser(User updated) async {
    updateCalls++;
    user = updated;
  }

  @override
  Future<void> signOut() async {
    signOutCalls++;
    user = null;
  }
}

class FakeDraftStore implements OnboardingDraftStore {
  final Map<String, String> timeZones = {};
  int writes = 0;

  String? get timeZone =>
      timeZones.values.isEmpty ? null : timeZones.values.last;

  @override
  Future<String?> readTimeZone(String userId) async => timeZones[userId];

  @override
  Future<void> writeTimeZone(String userId, String value) async {
    timeZones[userId] = value;
    writes++;
  }
}

/// Pumps a few frames without waiting for a periodic timer (the resend
/// countdown would keep `pumpAndSettle` from settling).
Future<void> pumpFrames(WidgetTester tester, [int count = 6]) async {
  for (var index = 0; index < count; index++) {
    await tester.pump(const Duration(milliseconds: 20));
  }
}

class OnboardingHarness {
  OnboardingHarness({
    this.api,
    this.passkeys,
    this.photoPicker,
    this.timeZone,
    this.session,
    this.draftStore,
    this.online = true,
    this.dark = false,
    this.textScale = 1,
    this.size = const Size(390, 844),
    this.safeArea = EdgeInsets.zero,
  });

  final FakeOnboardingApi? api;
  final FakePasskeyAuthenticator? passkeys;
  final FakeProfilePhotoPicker? photoPicker;
  final FakeTimeZoneService? timeZone;
  final FakeOnboardingSession? session;
  final FakeDraftStore? draftStore;
  final bool online;
  final bool dark;
  final double textScale;
  final Size size;
  final EdgeInsets safeArea;

  late final FakeOnboardingApi fakeApi = api ?? FakeOnboardingApi();
  late final FakePasskeyAuthenticator fakePasskeys =
      passkeys ?? FakePasskeyAuthenticator();
  late final FakeProfilePhotoPicker fakePhotoPicker =
      photoPicker ?? FakeProfilePhotoPicker();
  late final FakeTimeZoneService fakeTimeZone =
      timeZone ?? FakeTimeZoneService();
  late final FakeOnboardingSession fakeSession =
      session ?? FakeOnboardingSession();
  late final FakeDraftStore fakeDraftStore = draftStore ?? FakeDraftStore();

  Future<ProviderContainer> pump(WidgetTester tester, String location) async {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1;
    tester.view.padding = FakeViewPadding(
      top: safeArea.top,
      bottom: safeArea.bottom,
      left: safeArea.left,
      right: safeArea.right,
    );
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(tester.view.resetPadding);

    final router = GoRouter(
      initialLocation: location,
      routes: [
        ...featureModule.rootRoutes,
        GoRoute(
          path: '/home',
          builder: (context, state) => const Scaffold(body: Text('Home')),
        ),
      ],
    );
    addTearDown(router.dispose);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          onboardingApiProvider.overrideWithValue(fakeApi),
          onboardingPasskeyProvider.overrideWithValue(fakePasskeys),
          profilePhotoPickerProvider.overrideWithValue(fakePhotoPicker),
          timeZoneServiceProvider.overrideWithValue(fakeTimeZone),
          onboardingDraftStoreProvider.overrideWithValue(fakeDraftStore),
          onboardingSessionProvider.overrideWithValue(fakeSession),
          connectivityStatusProvider.overrideWithValue(
            AsyncData(
              online ? ConnectivityStatus.online : ConnectivityStatus.offline,
            ),
          ),
        ],
        child: MaterialApp.router(
          builder: textScale == 1
              ? null
              : (context, child) => MediaQuery(
                  data: MediaQuery.of(context)
                      .copyWith(textScaler: TextScaler.linear(textScale)),
                  child: child!,
                ),
          theme: UmbraTheme.light(umbraDeviceClassForWidth(size.width)),
          darkTheme: UmbraTheme.dark(umbraDeviceClassForWidth(size.width)),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          themeMode: dark ? ThemeMode.dark : ThemeMode.light,
          routerConfig: router,
        ),
      ),
    );
    await tester.pump();
    return ProviderScope.containerOf(
      tester.element(find.byType(MaterialApp).first),
    );
  }

  String currentLocation(WidgetTester tester) {
    final router = GoRouter.of(tester.element(find.byType(Scaffold).first));
    return router.state.uri.toString();
  }
}
