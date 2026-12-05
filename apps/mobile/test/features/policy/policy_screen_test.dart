import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/app.dart';
import 'package:umbra/app/router/app_router.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/policy/data/policy_models.dart';
import 'package:umbra/features/policy/data/policy_providers.dart';

import '../../core/support/fakes.dart';
import '../home/support/home_fakes.dart' as home;
import 'support/policy_fakes.dart';

Future<void> pumpPolicy(
  WidgetTester tester, {
  required FakePolicyApi api,
  FakePolicyCache? cache,
  ConnectivityStatus status = ConnectivityStatus.online,
  Size size = const Size(390, 844),
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);

  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        sessionStateProvider.overrideWithValue(
          AsyncData(SignedIn(testUser(displayName: 'Dana Whitfield'))),
        ),
        connectivityStatusProvider.overrideWithValue(AsyncData(status)),
        policyApiProvider.overrideWithValue(api),
        policyCacheProvider.overrideWithValue(cache ?? FakePolicyCache()),
        homeApiProvider.overrideWithValue(home.FakeHomeApi()),
        homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
        homeNowProvider.overrideWithValue(policyTestNow),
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
  container.read(appRouterProvider).go('/settings/policy');
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('the default decision card owns the first view and rows carry '
      'their scope, spend, and quiet window', (tester) async {
    final api = FakePolicyApi(
      rules: [
        policyRule('global-messaging', decision: 'allow'),
        policyRule(
          'friend-purchases',
          scopeType: 'relationship',
          scopeId: 'friendship-1',
          actionCategory: 'purchases',
          decision: 'ask',
          spendLimitCents: 5000,
          quietStart: '22:00',
          quietEnd: '07:00',
        ),
      ],
      scopes: policyScopes(friendships: {'friendship-1': 'Ravi Menon'}),
    );

    await pumpPolicy(tester, api: api);

    expect(find.text('When no rule matches'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.textContaining(r'Up to $50.00'), findsOneWidget);
    expect(find.textContaining('Quiet hours 22:00–07:00'), findsOneWidget);
    expect(
      tester.getTopLeft(find.text('When no rule matches')).dy,
      lessThan(tester.getTopLeft(find.text('Your rules')).dy),
    );

    await tester.tap(find.byKey(const ValueKey('policy-filter-messaging')));
    await tester.pumpAndSettle();

    expect(
      find.byKey(const ValueKey('policy-rule-global-messaging')),
      findsOneWidget,
    );
    expect(
      find.byKey(const ValueKey('policy-rule-friend-purchases')),
      findsNothing,
    );
  });

  testWidgets(
    'an empty list shows the documented defaults and the add action',
    (tester) async {
      await pumpPolicy(tester, api: FakePolicyApi());

      expect(find.text('No rules yet.'), findsOneWidget);
      expect(find.text('Add rule'), findsNWidgets(2));
      expect(find.text('When no rule matches'), findsOneWidget);
    },
  );

  testWidgets('a failed rule read shows the inline error and retries', (
    tester,
  ) async {
    final api = FakePolicyApi(
      rules: [policyRule('global-messaging')],
      listFailure: const NetworkFailure(),
    );

    await pumpPolicy(tester, api: api);

    expect(
      find.text('Policy could not load. Check your connection and try again.'),
      findsOneWidget,
    );
    expect(find.text('Try again'), findsOneWidget);

    api.listFailure = null;
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();

    expect(api.listCalls, 2);
    expect(
      find.byKey(const ValueKey('policy-rule-global-messaging')),
      findsOneWidget,
    );
  });

  testWidgets('offline shows the cached rules and disables editing', (
    tester,
  ) async {
    final cache = FakePolicyCache(
      rules: PolicyRulePage(
        items: [policyRule('global-messaging')],
        nextCursor: null,
      ),
      scopes: const PolicyScopes(),
    );

    await pumpPolicy(
      tester,
      api: FakePolicyApi(),
      cache: cache,
      status: ConnectivityStatus.offline,
    );

    expect(find.textContaining("You're offline."), findsOneWidget);
    expect(
      find.byKey(const ValueKey('policy-rule-global-messaging')),
      findsOneWidget,
    );
    final add = tester.widget<OutlinedButton>(
      find.widgetWithText(OutlinedButton, 'Add rule'),
    );
    expect(add.onPressed, isNull);
  });

  testWidgets('the default card renders on a tablet', (tester) async {
    await pumpPolicy(
      tester,
      size: const Size(900, 1200),
      api: FakePolicyApi(
        rules: [policyRule('global-messaging', decision: 'block')],
      ),
    );

    expect(find.text('When no rule matches'), findsOneWidget);
    expect(find.text('Block'), findsWidgets);
  });

  testWidgets('the default card and rows render on a tablet in dark mode', (
    tester,
  ) async {
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    addTearDown(tester.platformDispatcher.clearPlatformBrightnessTestValue);

    await pumpPolicy(
      tester,
      size: const Size(900, 1200),
      api: FakePolicyApi(
        rules: [
          policyRule(
            'friend-purchases',
            scopeType: 'relationship',
            scopeId: 'friendship-1',
            actionCategory: 'purchases',
            decision: 'ask',
            spendLimitCents: 5000,
          ),
        ],
        scopes: policyScopes(friendships: {'friendship-1': 'Ravi Menon'}),
      ),
    );

    expect(find.text('When no rule matches'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.textContaining(r'Up to $50.00'), findsOneWidget);
  });

  testWidgets('the policy screen survives the largest text scale', (
    tester,
  ) async {
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

    await pumpPolicy(
      tester,
      api: FakePolicyApi(
        rules: [policyRule('global-messaging')],
        scopes: policyScopes(friendships: {'friendship-1': 'Ravi Menon'}),
      ),
    );

    expect(find.text('When no rule matches'), findsOneWidget);
    expect(
      find.byKey(const ValueKey('policy-rule-global-messaging')),
      findsOneWidget,
    );
  });
}
