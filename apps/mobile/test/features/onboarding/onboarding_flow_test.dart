import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/app/app.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/onboarding/data/onboarding_providers.dart';

import '../../core/support/fakes.dart';
import '../home/support/home_fakes.dart';
import 'support/onboarding_fakes.dart';

void main() {
  testWidgets('registration continues into Profile Setup, not Home', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final api = FakeOnboardingApi();
    final sessionStore = FakeSessionStore();
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          sessionStoreProvider.overrideWithValue(sessionStore),
          connectivityStatusProvider.overrideWithValue(
            const AsyncData(ConnectivityStatus.online),
          ),
          onboardingApiProvider.overrideWithValue(api),
          onboardingPasskeyProvider.overrideWithValue(
            FakePasskeyAuthenticator(),
          ),
          profilePhotoPickerProvider.overrideWithValue(
            FakeProfilePhotoPicker(),
          ),
          timeZoneServiceProvider.overrideWithValue(FakeTimeZoneService()),
          onboardingDraftStoreProvider.overrideWithValue(FakeDraftStore()),
          homeApiProvider.overrideWithValue(FakeHomeApi()),
          homeCacheProvider.overrideWithValue(FakeHomeCache()),
        ],
        child: const UmbraApp(),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(Checkbox));
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Confirm and continue'));
    await tester.pumpAndSettle();

    expect(api.attestCalls, 1);
    await tester.enterText(find.byType(TextField).first, 'ama@example.com');
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();

    final router = GoRouter.of(tester.element(find.byType(Scaffold).first));
    expect(router.state.uri.path, '/onboarding/profile');
    expect(sessionStore.current, isNotNull);

    await tester.enterText(find.byType(TextField).first, 'Ama M.');
    final saveProfile = find.widgetWithText(FilledButton, 'Save and continue');
    await tester.ensureVisible(saveProfile);
    await tester.pump();
    await tester.tap(saveProfile);
    await tester.pumpAndSettle();

    expect(api.updateProfileCalls, 1);
    expect(router.state.uri.path, '/onboarding/shadow');

    await tester.enterText(find.byType(TextField).first, 'Sable');
    final finish = find.widgetWithText(FilledButton, 'Finish setup');
    await tester.ensureVisible(finish);
    await tester.pump();
    await tester.tap(finish);
    await tester.pumpAndSettle();

    expect(api.updateShadowCalls, 1);
    expect(router.state.uri.path, '/home');
    expect(find.text('Nothing needs you yet.'), findsOneWidget);
  });
}
