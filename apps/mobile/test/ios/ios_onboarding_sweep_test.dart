import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/features/onboarding/data/onboarding_providers.dart';
import 'package:umbra/features/onboarding/feature.dart';
import 'package:umbra/features/onboarding/presentation/welcome_screen.dart';

import '../core/support/fakes.dart';
import '../features/onboarding/support/onboarding_fakes.dart';
import 'support/ios_sweep_harness.dart';

/// Renders Screens 1-5 in the iOS-target frame at both declared device
/// classes and both colour modes (NFR-030, Screens 1-5, Flow 1).
void main() {
  setUpAll(loadSweepFonts);

  for (final device in SweepDevice.values) {
    for (final dark in [false, true]) {
      final mode = dark ? 'dark' : 'light';

      Future<void> shot(
        WidgetTester tester, {
        required String name,
        required String location,
        FakeOnboardingApi? api,
        FakeOnboardingSession? session,
        bool online = true,
        Widget? landing,
      }) async {
        await runSweep(tester, device, () async {
          final router = GoRouter(
            initialLocation: location,
            routes: [
              ...featureModule.rootRoutes,
              GoRoute(
                path: '/welcome-error',
                builder: (context, state) => const WelcomeScreen(
                  unresolvedLink: true,
                ),
              ),
              GoRoute(
                path: '/home',
                builder: (context, state) =>
                    landing ?? const Scaffold(body: Text('Home')),
              ),
            ],
          );
          addTearDown(router.dispose);
          await tester.pumpWidget(
            RepaintBoundary(
              key: sweepCaptureKey,
              child: ProviderScope(
                overrides: [
                  onboardingApiProvider.overrideWithValue(
                    api ?? FakeOnboardingApi(),
                  ),
                  onboardingPasskeyProvider.overrideWithValue(
                    FakePasskeyAuthenticator(),
                  ),
                  profilePhotoPickerProvider.overrideWithValue(
                    FakeProfilePhotoPicker(),
                  ),
                  timeZoneServiceProvider.overrideWithValue(
                    FakeTimeZoneService(),
                  ),
                  onboardingDraftStoreProvider.overrideWithValue(
                    FakeDraftStore(),
                  ),
                  onboardingSessionProvider.overrideWithValue(
                    session ?? FakeOnboardingSession(user: testUser()),
                  ),
                  connectivityStatusProvider.overrideWithValue(
                    AsyncData(
                      online
                          ? ConnectivityStatus.online
                          : ConnectivityStatus.offline,
                    ),
                  ),
                ],
                child: sweepRouterApp(router, device: device, dark: dark),
              ),
            ),
          );
          await pumpFrames(tester, 12);
          expect(tester.takeException(), isNull);
          await captureSweep(
            tester,
            name,
            device: device,
            dark: dark,
          );
        });
      }

      testWidgets('${device.label}/$mode: Screen 1 Welcome', (tester) async {
        await shot(
          tester,
          name: '01-welcome-default',
          location: '/welcome',
          session: FakeOnboardingSession(),
        );
      });

      testWidgets('${device.label}/$mode: Screen 1 Welcome offline', (
        tester,
      ) async {
        await shot(
          tester,
          name: '01-welcome-offline',
          location: '/welcome',
          session: FakeOnboardingSession(),
          online: false,
        );
      });

      testWidgets('${device.label}/$mode: Screen 1 Welcome error', (
        tester,
      ) async {
        await shot(
          tester,
          name: '01-welcome-error',
          location: '/welcome-error',
          session: FakeOnboardingSession(),
        );
      });

      testWidgets('${device.label}/$mode: Screen 2 Age attestation', (
        tester,
      ) async {
        await shot(tester, name: '02-age-default', location: '/age');
      });

      testWidgets('${device.label}/$mode: Screen 3 Create account', (
        tester,
      ) async {
        await shot(
          tester,
          name: '03-create-account-default',
          location: '/sign-up',
          session: FakeOnboardingSession(),
        );
      });

      testWidgets('${device.label}/$mode: Screen 4 Profile setup', (
        tester,
      ) async {
        await shot(
          tester,
          name: '04-profile-default',
          location: '/onboarding/profile',
        );
      });

      testWidgets('${device.label}/$mode: Screen 5 Shadow introduction', (
        tester,
      ) async {
        await shot(
          tester,
          name: '05-shadow-intro-default',
          location: '/onboarding/shadow',
        );
      });
    }
  }
}
