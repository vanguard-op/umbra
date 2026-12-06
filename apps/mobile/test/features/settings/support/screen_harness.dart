import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/settings/data/settings_providers.dart';
import 'package:umbra/features/settings/presentation/settings_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../../core/support/fakes.dart';
import 'settings_fakes.dart';

Future<void> pumpSettingsScreen(
  WidgetTester tester, {
  FakeSettingsApi? api,
  FakeSettingsCache? cache,
  bool online = true,
  UmbraDeviceClass deviceClass = UmbraDeviceClass.mobile,
  bool settle = true,
  bool dark = false,
}) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        settingsApiProvider.overrideWithValue(api ?? FakeSettingsApi()),
        settingsCacheProvider.overrideWithValue(cache ?? FakeSettingsCache()),
        settingsTimeZonesProvider.overrideWithValue(const [
          'Etc/UTC',
          'Europe/London',
        ]),
        isOnlineProvider.overrideWithValue(online),
        sessionStateProvider.overrideWithValue(
          AsyncData<SessionState>(SignedIn(testUser())),
        ),
      ],
      child: MaterialApp(
        theme: dark
            ? UmbraTheme.dark(deviceClass)
            : UmbraTheme.light(deviceClass),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: const SettingsScreen(),
      ),
    ),
  );
  if (settle) {
    await tester.pumpAndSettle();
  } else {
    await tester.pump();
  }
}
