import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/home/presentation/digest_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'home_fakes.dart';
import 'home_screen_harness.dart';

/// Pumps Screen 27 behind a real go_router so a row can be followed to its
/// thread or Action Detail and the earlier-digest selector can change the
/// route (Screen 27, Flow 11).
Future<GoRouter> pumpDigest(
  WidgetTester tester, {
  String initialLocation = '/digest',
  FakeHomeApi? api,
  FakeHomeCache? cache,
  bool online = true,
  Size size = const Size(390, 844),
  Brightness brightness = Brightness.light,
  double textScale = 1,
  RecordingTelemetryClient? telemetry,
  bool settle = true,
}) async {
  setViewport(tester, size: size);
  final router = GoRouter(
    initialLocation: initialLocation,
    routes: [
      GoRoute(
        path: '/home',
        builder: (context, state) =>
            const Scaffold(body: Text('home destination')),
      ),
      GoRoute(
        path: '/digest',
        builder: (context, state) => DigestScreen(
          digestId: state.uri.queryParameters['digest'],
        ),
      ),
      GoRoute(
        path: '/threads/:threadId',
        builder: (context, state) =>
            const Scaffold(body: Text('thread destination')),
      ),
      GoRoute(
        path: '/activity',
        builder: (context, state) =>
            Scaffold(body: Text('log destination ${state.uri}')),
      ),
      GoRoute(
        path: '/activity/:actionId',
        builder: (context, state) =>
            const Scaffold(body: Text('action destination')),
      ),
      GoRoute(
        path: '/settings',
        builder: (context, state) =>
            const Scaffold(body: Text('settings destination')),
      ),
    ],
  );
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        homeApiProvider.overrideWithValue(api ?? FakeHomeApi()),
        homeCacheProvider.overrideWithValue(cache ?? FakeHomeCache()),
        homeNowProvider.overrideWithValue(homeTestNow),
        isOnlineProvider.overrideWithValue(online),
        sessionStateProvider.overrideWithValue(AsyncData(SignedIn(homeOwner()))),
        if (telemetry != null)
          telemetryClientProvider.overrideWithValue(telemetry),
      ],
      child: MaterialApp.router(
        routerConfig: router,
        theme: homeTheme(brightness, size.width),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        builder: textScale == 1
            ? null
            : (context, child) => MediaQuery(
                data: MediaQuery.of(context).copyWith(
                  textScaler: TextScaler.linear(textScale),
                ),
                child: child!,
              ),
      ),
    ),
  );
  if (settle) {
    await tester.pumpAndSettle();
  } else {
    await tester.pump();
  }
  return router;
}
