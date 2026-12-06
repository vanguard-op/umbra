import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/policy/data/policy_providers.dart';
import 'package:umbra/features/policy/presentation/policy_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../../core/support/fakes.dart';
import 'policy_fakes.dart';

Future<void> pumpPolicyScreen(
  WidgetTester tester, {
  FakePolicyApi? api,
  FakePolicyCache? cache,
  bool online = true,
  UmbraDeviceClass deviceClass = UmbraDeviceClass.mobile,
  bool settle = true,
  bool dark = false,
}) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        policyApiProvider.overrideWithValue(api ?? FakePolicyApi()),
        policyCacheProvider.overrideWithValue(cache ?? FakePolicyCache()),
        policyLocaleProvider.overrideWithValue('en-US'),
        policyTimeZoneProvider.overrideWithValue('Etc/UTC'),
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
        home: const PolicyScreen(),
      ),
    ),
  );
  if (settle) {
    await tester.pumpAndSettle();
  } else {
    await tester.pump();
  }
}
