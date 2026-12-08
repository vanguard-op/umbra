import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_controller.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/features/settings/data/privacy_providers.dart';
import 'package:umbra/features/settings/data/settings_providers.dart';
import 'package:umbra/features/settings/presentation/privacy_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../../core/support/fakes.dart';
import 'settings_fakes.dart';

/// A launcher that records the contact path without touching the platform.
class RecordingPrivacyLauncher {
  RecordingPrivacyLauncher({this.opened = true});

  final List<Uri> uris = [];
  bool opened;

  Future<bool> call(Uri uri) async {
    uris.add(uri);
    return opened;
  }
}

/// A telemetry identity with no preferences or package-info channel.
class FakeTelemetryIdentityStore extends TelemetryIdentityStore {
  @override
  Future<TelemetryIdentity> load() async => const TelemetryIdentity(
    anonymousId: 'anonymous-test',
    sessionId: 'session-test',
    platform: 'test',
    appVersion: '0.1.0',
    locale: 'en-US',
  );
}

/// A session controller with no secure store or network.
class FakeSessionController extends SessionController {
  int signOutCalls = 0;

  @override
  Future<SessionState> build() async => SignedIn(settingsUser());

  @override
  Future<void> signOut() async {
    signOutCalls++;
    state = const AsyncData(SignedOut());
  }
}

class PrivacyHarness {
  PrivacyHarness({
    required this.api,
    required this.cache,
    required this.session,
    required this.launcher,
    required this.sink,
    required this.telemetry,
    required this.online,
  });

  final FakeSettingsApi api;
  final FakeSettingsCache cache;
  final FakeSessionController session;
  final RecordingPrivacyLauncher launcher;
  final RecordingTelemetrySink sink;
  final TelemetryClient telemetry;
  final bool online;

  Iterable<Map<String, Object?>> events(String name) =>
      sink.payloads.where((payload) => payload['event'] == name);
}

/// Pumps Screen 24 with fakes for the API, cache, session, telemetry, and
/// contact launcher.
Future<PrivacyHarness> pumpPrivacyScreen(
  WidgetTester tester, {
  FakeSettingsApi? api,
  FakeSettingsCache? cache,
  FakeSessionController? session,
  RecordingPrivacyLauncher? launcher,
  bool online = true,
  bool dark = false,
  UmbraDeviceClass deviceClass = UmbraDeviceClass.mobile,
  Size size = const Size(390, 844),
  bool settle = true,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);

  final fakeApi = api ?? FakeSettingsApi();
  // Events are consent-gated; the default fixture is an owner who accepted
  // analytics so a test can assert EVT-033 and EVT-034.
  final fakeCache = cache ?? FakeSettingsCache(consent: true);
  final fakeSession = session ?? FakeSessionController();
  final fakeLauncher = launcher ?? RecordingPrivacyLauncher();
  final sink = RecordingTelemetrySink();
  final telemetry = TelemetryClient(
    identityStore: FakeTelemetryIdentityStore(),
    sink: sink,
  );
  await telemetry.initialize();
  telemetry.setConsent(true);

  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        settingsApiProvider.overrideWithValue(fakeApi),
        settingsCacheProvider.overrideWithValue(fakeCache),
        isOnlineProvider.overrideWithValue(online),
        sessionControllerProvider.overrideWith(() => fakeSession),
        telemetryClientProvider.overrideWithValue(telemetry),
        privacyContactLauncherProvider.overrideWithValue(fakeLauncher.call),
      ],
      child: MaterialApp(
        theme: dark
            ? UmbraTheme.dark(deviceClass)
            : UmbraTheme.light(deviceClass),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: const PrivacyScreen(),
      ),
    ),
  );
  if (settle) {
    await tester.pumpAndSettle();
  } else {
    await tester.pump();
  }

  return PrivacyHarness(
    api: fakeApi,
    cache: fakeCache,
    session: fakeSession,
    launcher: fakeLauncher,
    sink: sink,
    telemetry: telemetry,
    online: online,
  );
}
