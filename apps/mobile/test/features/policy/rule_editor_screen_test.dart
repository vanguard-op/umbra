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
import 'package:umbra/features/policy/data/policy_providers.dart';

import '../../core/support/fakes.dart';
import '../home/support/home_fakes.dart' as home;
import 'support/policy_fakes.dart';

Future<home.RecordingTelemetryClient> pumpEditor(
  WidgetTester tester, {
  required FakePolicyApi api,
  required String location,
  Size size = const Size(390, 844),
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);

  final telemetry = home.RecordingTelemetryClient();

  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        sessionStateProvider.overrideWithValue(
          AsyncData(SignedIn(testUser(displayName: 'Dana Whitfield'))),
        ),
        connectivityStatusProvider.overrideWithValue(
          const AsyncData(ConnectivityStatus.online),
        ),
        policyApiProvider.overrideWithValue(api),
        policyCacheProvider.overrideWithValue(FakePolicyCache()),
        homeApiProvider.overrideWithValue(home.FakeHomeApi()),
        homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
        homeNowProvider.overrideWithValue(policyTestNow),
        telemetryClientProvider.overrideWithValue(telemetry),
      ],
      child: const UmbraApp(),
    ),
  );
  await tester.pumpAndSettle();

  final container = ProviderScope.containerOf(
    tester.element(find.byType(UmbraApp)),
  );
  container.read(appRouterProvider).go(location);
  await tester.pumpAndSettle();
  return telemetry;
}

Future<void> chooseCategory(WidgetTester tester, String label) async {
  await tester.tap(find.byKey(const ValueKey('rule-editor-category')));
  await tester.pumpAndSettle();
  await tester.tap(find.text(label).last);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('a new rule keeps Save disabled until a category is chosen, then '
      'creates it and emits EVT-027', (tester) async {
    final api = FakePolicyApi();
    final telemetry = await pumpEditor(
      tester,
      api: api,
      location: '/settings/policy/new',
    );

    expect(find.text('New rule'), findsOneWidget);
    expect(find.text('No quiet window applies.'), findsOneWidget);
    expect(
      tester
          .widget<FilledButton>(find.byKey(const ValueKey('rule-editor-save')))
          .onPressed,
      isNull,
    );

    await chooseCategory(tester, 'Purchases');

    expect(
      tester
          .widget<FilledButton>(find.byKey(const ValueKey('rule-editor-save')))
          .onPressed,
      isNotNull,
    );

    final save = find.byKey(const ValueKey('rule-editor-save'));
    await tester.ensureVisible(save);
    await tester.tap(save);
    await tester.pumpAndSettle();

    expect(api.createCalls, 1);
    expect(api.createdDrafts.single.actionCategory, 'purchases');
    expect(api.createdDrafts.single.decision, 'ask');
    expect(api.createdDrafts.single.scopeType, 'global');
    expect(telemetry.events, hasLength(1));
    expect(telemetry.events.single.name, 'policy_rule_changed');
    expect(telemetry.events.single.properties, {
      'actionCategory': 'purchases',
      'decision': 'ask',
      'scopeType': 'global',
    });
    // Saving returns to Policy.
    expect(find.text('When no rule matches'), findsOneWidget);
  });

  testWidgets('quiet hours classify overnight and equal, and an incomplete '
      'pair disables Save', (tester) async {
    await pumpEditor(
      tester,
      api: FakePolicyApi(),
      location: '/settings/policy/new',
    );
    await chooseCategory(tester, 'Scheduling');

    final start = find.byKey(const ValueKey('rule-editor-quiet-start'));
    final end = find.byKey(const ValueKey('rule-editor-quiet-end'));

    await tester.ensureVisible(start);
    await tester.enterText(start, '22:00');
    await tester.enterText(end, '07:00');
    await tester.pump();
    expect(
      find.text('This window runs overnight and ends the next day.'),
      findsOneWidget,
    );

    await tester.enterText(end, '22:00');
    await tester.pump();
    expect(
      find.text('Start and end match, so no quiet window applies.'),
      findsOneWidget,
    );

    await tester.enterText(end, '');
    await tester.pump();
    expect(find.text('Enter both times, or leave both empty.'), findsWidgets);
    expect(
      tester
          .widget<FilledButton>(find.byKey(const ValueKey('rule-editor-save')))
          .onPressed,
      isNull,
    );
  });

  testWidgets('a narrower rule for the same action warns that it wins', (
    tester,
  ) async {
    final api = FakePolicyApi(
      rules: [
        policyRule(
          'friend-scheduling',
          scopeType: 'relationship',
          scopeId: 'friendship-1',
          actionCategory: 'scheduling',
          decision: 'ask',
        ),
      ],
      scopes: policyScopes(friendships: {'friendship-1': 'Ravi Menon'}),
    );

    await pumpEditor(tester, api: api, location: '/settings/policy/new');
    await chooseCategory(tester, 'Scheduling');

    expect(find.text('A more specific rule wins.'), findsOneWidget);
    expect(find.textContaining('Ravi Menon'), findsWidgets);
  });

  testWidgets('a duplicate scope on save keeps the editor open with the '
      'conflict notice', (tester) async {
    final api = FakePolicyApi(writeFailure: const ConflictFailure());

    await pumpEditor(tester, api: api, location: '/settings/policy/new');
    await chooseCategory(tester, 'Messaging');
    final save = find.byKey(const ValueKey('rule-editor-save'));
    await tester.ensureVisible(save);
    await tester.tap(save);
    await tester.pumpAndSettle();

    expect(api.createCalls, 1);
    expect(find.text('A rule already covers this scope.'), findsOneWidget);
    expect(find.text('Save rule'), findsOneWidget);
  });

  testWidgets('the editor renders on a tablet in dark mode', (tester) async {
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    addTearDown(tester.platformDispatcher.clearPlatformBrightnessTestValue);

    await pumpEditor(
      tester,
      api: FakePolicyApi(),
      location: '/settings/policy/new',
      size: const Size(900, 1200),
    );

    expect(find.text('New rule'), findsOneWidget);
    expect(find.text('Rule summary'), findsOneWidget);
    expect(find.text('Quiet hours'), findsOneWidget);
  });

  testWidgets('a missing rule explains that it no longer exists', (
    tester,
  ) async {
    await pumpEditor(
      tester,
      api: FakePolicyApi(getFailure: const NotFoundFailure()),
      location: '/settings/policy/gone',
    );

    expect(find.text('This rule no longer exists.'), findsOneWidget);
    expect(find.text('Back to policy'), findsWidgets);
  });

  testWidgets('editing a rule loads its fields and deletes it with EVT-027', (
    tester,
  ) async {
    final api = FakePolicyApi(
      rules: [
        policyRule(
          'global-purchases',
          actionCategory: 'purchases',
          decision: 'ask',
          spendLimitCents: 5000,
          quietStart: '22:00',
          quietEnd: '07:00',
        ),
      ],
    );
    final telemetry = await pumpEditor(
      tester,
      api: api,
      location: '/settings/policy/global-purchases',
    );

    expect(find.text('Edit rule'), findsOneWidget);

    final delete = find.widgetWithText(OutlinedButton, 'Delete rule');
    await tester.ensureVisible(delete);
    await tester.tap(delete);
    await tester.pumpAndSettle();

    expect(find.text('Delete this rule?'), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, 'Delete rule'));
    await tester.pumpAndSettle();

    expect(api.deleteCalls, 1);
    expect(api.deletedIds.single, 'global-purchases');
    expect(telemetry.events.single.name, 'policy_rule_changed');
    expect(telemetry.events.single.properties, {
      'actionCategory': 'purchases',
      'decision': 'ask',
      'scopeType': 'global',
    });
    expect(find.text('When no rule matches'), findsOneWidget);
  });
}
