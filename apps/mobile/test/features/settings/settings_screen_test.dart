import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/app.dart';
import 'package:umbra/app/router/app_router.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/memory/data/memory_providers.dart';
import 'package:umbra/features/policy/data/policy_providers.dart';
import 'package:umbra/features/settings/data/settings_providers.dart';

import '../../core/support/fakes.dart';
import '../home/support/home_fakes.dart' as home;
import '../memory/support/memory_fakes.dart';
import '../policy/support/policy_fakes.dart';
import 'support/settings_fakes.dart';

Future<FakeSessionStore> pumpSettings(
  WidgetTester tester, {
  required FakeSettingsApi api,
  FakeSettingsCache? cache,
  ConnectivityStatus status = ConnectivityStatus.online,
}) async {
  tester.view.physicalSize = const Size(390, 844);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);

  final store = FakeSessionStore(
    tokens: AuthTokens(
      accessToken: 'access',
      refreshToken: 'refresh',
      expiresAt: DateTime.utc(2030, 1, 1),
    ),
    user: settingsUser(),
  );

  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        sessionStateProvider.overrideWithValue(
          AsyncData(SignedIn(settingsUser())),
        ),
        sessionStoreProvider.overrideWithValue(store),
        connectivityStatusProvider.overrideWithValue(AsyncData(status)),
        settingsApiProvider.overrideWithValue(api),
        settingsCacheProvider.overrideWithValue(
          cache ?? FakeSettingsCache(profile: settingsUser()),
        ),
        policyApiProvider.overrideWithValue(FakePolicyApi()),
        policyCacheProvider.overrideWithValue(FakePolicyCache()),
        memoryApiProvider.overrideWithValue(FakeMemoryApi()),
        memoryCacheProvider.overrideWithValue(FakeMemoryCache()),
        homeApiProvider.overrideWithValue(home.FakeHomeApi()),
        homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
        homeNowProvider.overrideWithValue(settingsTestNow),
        telemetryClientProvider.overrideWithValue(
          home.RecordingTelemetryClient(),
        ),
      ],
      child: const UmbraApp(),
    ),
  );
  await tester.pumpAndSettle();

  final container = ProviderScope.containerOf(
    tester.element(find.byType(UmbraApp)),
  );
  container.read(appRouterProvider).go('/settings');
  await tester.pumpAndSettle();
  return store;
}

void main() {
  testWidgets('the profile block owns the first view above the controls', (
    tester,
  ) async {
    await pumpSettings(tester, api: FakeSettingsApi());

    expect(find.text('Your profile'), findsOneWidget);
    expect(find.text('dana@example.com'), findsOneWidget);
    expect(find.text('Dana Whitfield'), findsOneWidget);
    expect(
      tester.getTopLeft(find.text('Your profile')).dy,
      lessThan(tester.getTopLeft(find.text('Controls')).dy),
    );
    expect(find.text('Shadow memory'), findsOneWidget);
    expect(find.text('Privacy and data'), findsOneWidget);
  });

  testWidgets('an empty display name marks the field and disables Save', (
    tester,
  ) async {
    await pumpSettings(tester, api: FakeSettingsApi());

    await tester.enterText(find.byKey(const ValueKey('settings-name')), '');
    await tester.pump();

    expect(find.text('Enter the name friends will see.'), findsOneWidget);
    expect(
      tester
          .widget<FilledButton>(find.byKey(const ValueKey('settings-save')))
          .onPressed,
      isNull,
    );
  });

  testWidgets('saving the profile updates the owner and confirms it', (
    tester,
  ) async {
    final api = FakeSettingsApi();
    await pumpSettings(tester, api: api);

    await tester.enterText(
      find.byKey(const ValueKey('settings-name')),
      'Dana W.',
    );
    await tester.pump();
    await tester.tap(find.byKey(const ValueKey('settings-save')));
    await tester.pumpAndSettle();

    expect(api.writeCalls, 1);
    expect(api.lastDisplayName, 'Dana W.');
    expect(find.text('Profile saved.'), findsOneWidget);
  });

  testWidgets('offline shows cached values and disables Save', (tester) async {
    await pumpSettings(
      tester,
      api: FakeSettingsApi(),
      cache: FakeSettingsCache(profile: settingsUser()),
      status: ConnectivityStatus.offline,
    );

    expect(find.textContaining("You're offline."), findsOneWidget);
    expect(find.text('Dana Whitfield'), findsOneWidget);
    expect(
      tester
          .widget<FilledButton>(find.byKey(const ValueKey('settings-save')))
          .onPressed,
      isNull,
    );
  });

  testWidgets(
    'a failed profile read stays inline while the profile is usable',
    (tester) async {
      await pumpSettings(
        tester,
        api: FakeSettingsApi(readFailure: const NetworkFailure()),
      );

      expect(
        find.text(
          'Settings could not load. Check your connection and try again.',
        ),
        findsOneWidget,
      );
      expect(find.text('Your profile'), findsOneWidget);
    },
  );

  testWidgets('the Policy path opens Screen 12', (tester) async {
    await pumpSettings(tester, api: FakeSettingsApi());

    final policy = find.text('Policy');
    await tester.ensureVisible(policy);
    await tester.tap(policy);
    await tester.pumpAndSettle();

    expect(find.text('When no rule matches'), findsOneWidget);
  });

  testWidgets('the privacy link opens the data controls and keeps the choice', (
    tester,
  ) async {
    final cache = FakeSettingsCache(profile: settingsUser());
    await pumpSettings(tester, api: FakeSettingsApi(), cache: cache);

    final privacy = find.text('Privacy and data');
    await tester.ensureVisible(privacy);
    await tester.tap(privacy);
    await tester.pumpAndSettle();

    expect(find.text('Share anonymous product analytics'), findsOneWidget);
    await tester.tap(find.text('Share anonymous product analytics'));
    await tester.pumpAndSettle();

    expect(cache.consent, isTrue);
    expect(cache.consentWrites, 1);
    expect(
      find.text('Analytics preference saved on this device.'),
      findsOneWidget,
    );
  });

  testWidgets('the profile and controls render on a tablet in dark mode', (
    tester,
  ) async {
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    addTearDown(tester.platformDispatcher.clearPlatformBrightnessTestValue);
    tester.view.physicalSize = const Size(900, 1200);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          sessionStateProvider.overrideWithValue(
            AsyncData(SignedIn(settingsUser())),
          ),
          sessionStoreProvider.overrideWithValue(FakeSessionStore()),
          connectivityStatusProvider.overrideWithValue(
            const AsyncData(ConnectivityStatus.online),
          ),
          settingsApiProvider.overrideWithValue(FakeSettingsApi()),
          settingsCacheProvider.overrideWithValue(
            FakeSettingsCache(profile: settingsUser()),
          ),
          policyApiProvider.overrideWithValue(FakePolicyApi()),
          policyCacheProvider.overrideWithValue(FakePolicyCache()),
          memoryApiProvider.overrideWithValue(FakeMemoryApi()),
          memoryCacheProvider.overrideWithValue(FakeMemoryCache()),
          homeApiProvider.overrideWithValue(home.FakeHomeApi()),
          homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
          homeNowProvider.overrideWithValue(settingsTestNow),
          telemetryClientProvider.overrideWithValue(
            home.RecordingTelemetryClient(),
          ),
        ],
        child: const UmbraApp(),
      ),
    );
    await tester.pumpAndSettle();
    final container = ProviderScope.containerOf(
      tester.element(find.byType(UmbraApp)),
    );
    container.read(appRouterProvider).go('/settings');
    await tester.pumpAndSettle();

    expect(find.text('Your profile'), findsOneWidget);
    expect(find.text('Controls'), findsOneWidget);
    expect(find.text('Sign out'), findsWidgets);
  });

  testWidgets('the composed settings screen survives the largest text scale', (
    tester,
  ) async {
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

    await pumpSettings(tester, api: FakeSettingsApi());

    expect(find.text('Your profile'), findsOneWidget);
    expect(find.text('Dana Whitfield'), findsOneWidget);
  });

  testWidgets('sign out clears the stored credential', (tester) async {
    final store = await pumpSettings(tester, api: FakeSettingsApi());

    final signOut = find.widgetWithText(OutlinedButton, 'Sign out');
    await tester.ensureVisible(signOut);
    await tester.tap(signOut);
    await tester.pumpAndSettle();

    expect(store.current, isNull);
  });
}
