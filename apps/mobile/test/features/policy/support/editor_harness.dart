import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/policy/data/policy_providers.dart';
import 'package:umbra/features/policy/presentation/policy_rule_editor_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../../core/support/fakes.dart';
import 'policy_fakes.dart';

Future<void> pumpRuleEditor(
  WidgetTester tester, {
  required String ruleId,
  required FakePolicyApi api,
  FakePolicyCache? cache,
  UmbraDeviceClass deviceClass = UmbraDeviceClass.mobile,
  bool settle = true,
  bool dark = false,
}) async {
  final router = GoRouter(
    initialLocation: '/settings/policy/$ruleId',
    routes: [
      GoRoute(
        path: '/settings/policy',
        builder: (context, state) => const Scaffold(body: Text('policy-page')),
        routes: [
          GoRoute(
            path: ':ruleId',
            builder: (context, state) => PolicyRuleEditorScreen(
              ruleId: state.pathParameters['ruleId'] ?? '',
            ),
          ),
        ],
      ),
    ],
  );

  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        policyApiProvider.overrideWithValue(api),
        policyCacheProvider.overrideWithValue(cache ?? FakePolicyCache()),
        policyLocaleProvider.overrideWithValue('en-US'),
        policyTimeZoneProvider.overrideWithValue('Europe/London'),
        isOnlineProvider.overrideWithValue(true),
        sessionStateProvider.overrideWithValue(
          AsyncData<SessionState>(SignedIn(testUser())),
        ),
      ],
      child: MaterialApp.router(
        routerConfig: router,
        theme: dark
            ? UmbraTheme.dark(deviceClass)
            : UmbraTheme.light(deviceClass),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
      ),
    ),
  );

  if (settle) {
    await tester.pumpAndSettle();
  } else {
    await tester.pump();
  }
}

Finder fieldWithLabel(String label) {
  return find.byWidgetPredicate(
    (widget) => widget is TextField && widget.decoration?.labelText == label,
  );
}
