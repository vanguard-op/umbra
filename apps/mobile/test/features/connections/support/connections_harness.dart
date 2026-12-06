import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/connections/data/connections_providers.dart';
import 'package:umbra/features/connections/presentation/connections_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../../core/support/fakes.dart';
import 'connections_fakes.dart';

ThemeData connectionsTheme(Brightness brightness, double width) {
  final device = umbraDeviceClassForWidth(width);
  return brightness == Brightness.dark
      ? UmbraTheme.dark(device)
      : UmbraTheme.light(device);
}

Widget connectionsApp(
  Widget child, {
  required ThemeData theme,
  double textScale = 1,
}) {
  return MaterialApp(
    theme: theme,
    builder: textScale == 1
        ? null
        : (context, child) => MediaQuery(
            data: MediaQuery.of(
              context,
            ).copyWith(textScaler: TextScaler.linear(textScale)),
            child: child!,
          ),
    localizationsDelegates: AppLocalizations.localizationsDelegates,
    supportedLocales: AppLocalizations.supportedLocales,
    home: child,
  );
}

Future<void> pumpConnections(
  WidgetTester tester, {
  FakeConnectionsApi? api,
  FakeConnectionsCache? cache,
  FakeBrowserLauncher? launcher,
  bool online = true,
  Size size = const Size(390, 844),
  Brightness brightness = Brightness.light,
  double textScale = 1,
  bool settle = true,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);

  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        connectionsApiProvider.overrideWithValue(api ?? FakeConnectionsApi()),
        connectionsCacheProvider.overrideWithValue(
          cache ?? FakeConnectionsCache(),
        ),
        browserLauncherProvider.overrideWithValue(
          launcher ?? FakeBrowserLauncher(),
        ),
        isOnlineProvider.overrideWithValue(online),
        sessionStateProvider.overrideWithValue(AsyncData(SignedIn(testUser()))),
      ],
      child: connectionsApp(
        const ConnectionsScreen(),
        theme: connectionsTheme(brightness, size.width),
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
