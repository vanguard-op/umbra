import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/activity/data/activity_providers.dart';
import 'package:umbra/features/activity/presentation/action_detail_screen.dart';
import 'package:umbra/features/activity/presentation/action_log_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../../core/support/fakes.dart';
import 'activity_fakes.dart';

final activityTestNow = DateTime.utc(2026, 12, 5, 12);

ThemeData activityTheme(Brightness brightness, double width) {
  final device = umbraDeviceClassForWidth(width);
  return brightness == Brightness.dark
      ? UmbraTheme.dark(device)
      : UmbraTheme.light(device);
}

Widget activityApp(
  Widget child, {
  required ThemeData theme,
  double textScale = 1,
}) {
  return MaterialApp(
    theme: theme,
    builder: textScale == 1
        ? null
        : (context, child) => MediaQuery(
            data: MediaQuery.of(context)
                .copyWith(textScaler: TextScaler.linear(textScale)),
            child: child!,
          ),
    localizationsDelegates: AppLocalizations.localizationsDelegates,
    supportedLocales: AppLocalizations.supportedLocales,
    home: child,
  );
}

void setActivityViewport(
  WidgetTester tester, {
  Size size = const Size(390, 844),
}) {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
}

Future<void> pumpActionLog(
  WidgetTester tester, {
  FakeActivityApi? api,
  FakeActivityCache? cache,
  bool online = true,
  Size size = const Size(390, 844),
  Brightness brightness = Brightness.light,
  double textScale = 1,
  bool settle = true,
}) async {
  setActivityViewport(tester, size: size);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        activityApiProvider.overrideWithValue(api ?? FakeActivityApi()),
        activityCacheProvider.overrideWithValue(cache ?? FakeActivityCache()),
        activityNowProvider.overrideWithValue(activityTestNow),
        isOnlineProvider.overrideWithValue(online),
        sessionStateProvider.overrideWithValue(AsyncData(SignedIn(testUser()))),
      ],
      child: activityApp(
        const ActionLogScreen(),
        theme: activityTheme(brightness, size.width),
        textScale: textScale,
      ),
    ),
  );
  if (settle) {
    await tester.pumpAndSettle();
  } else {
    await tester.pump();
  }
}

/// Pumps Screen 15 behind a real go_router so the location query that carries
/// the date range can be read and changed the way the app does (Screen 15 Date
/// range filter).
Future<GoRouter> pumpRoutedActionLog(
  WidgetTester tester, {
  String initialLocation = '/activity',
  FakeActivityApi? api,
  FakeActivityCache? cache,
  bool online = true,
  Size size = const Size(390, 844),
  Brightness brightness = Brightness.light,
  double textScale = 1,
}) async {
  setActivityViewport(tester, size: size);
  final router = GoRouter(
    initialLocation: initialLocation,
    routes: [
      GoRoute(
        path: '/home',
        builder: (context, state) => const Scaffold(body: Text('home-page')),
      ),
      GoRoute(
        path: '/activity',
        builder: (context, state) => const ActionLogScreen(),
      ),
    ],
  );
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        activityApiProvider.overrideWithValue(api ?? FakeActivityApi()),
        activityCacheProvider.overrideWithValue(cache ?? FakeActivityCache()),
        activityNowProvider.overrideWithValue(activityTestNow),
        isOnlineProvider.overrideWithValue(online),
        sessionStateProvider.overrideWithValue(AsyncData(SignedIn(testUser()))),
      ],
      child: MaterialApp.router(
        routerConfig: router,
        theme: activityTheme(brightness, size.width),
        builder: (context, child) => textScale == 1
            ? child!
            : MediaQuery(
                data: MediaQuery.of(context)
                    .copyWith(textScaler: TextScaler.linear(textScale)),
                child: child!,
              ),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
      ),
    ),
  );
  await tester.pumpAndSettle();
  return router;
}

Future<void> pumpActionDetail(
  WidgetTester tester, {
  required String actionId,
  FakeActivityApi? api,
  FakeActivityBrowserLauncher? launcher,
  bool online = true,
  Size size = const Size(390, 844),
  Brightness brightness = Brightness.light,
  double textScale = 1,
  bool settle = true,
}) async {
  setActivityViewport(tester, size: size);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        activityApiProvider.overrideWithValue(api ?? FakeActivityApi()),
        activityCacheProvider.overrideWithValue(FakeActivityCache()),
        activityNowProvider.overrideWithValue(activityTestNow),
        activityBrowserLauncherProvider.overrideWithValue(
          launcher ?? FakeActivityBrowserLauncher(),
        ),
        isOnlineProvider.overrideWithValue(online),
        sessionStateProvider.overrideWithValue(AsyncData(SignedIn(testUser()))),
      ],
      child: activityApp(
        ActionDetailScreen(actionId: actionId),
        theme: activityTheme(brightness, size.width),
        textScale: textScale,
      ),
    ),
  );
  if (settle) {
    await tester.pumpAndSettle();
  } else {
    await tester.pump();
  }
}
