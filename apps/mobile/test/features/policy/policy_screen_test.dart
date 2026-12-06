import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/policy/data/policy_models.dart';
import 'package:umbra/features/policy/presentation/policy_screen.dart';
import 'package:umbra/features/policy/presentation/widgets/default_policy_card.dart';
import 'package:umbra/features/policy/presentation/widgets/policy_filter_bar.dart';
import 'package:umbra/features/policy/presentation/widgets/policy_rule_row.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import 'support/policy_fakes.dart';
import 'support/screen_harness.dart';

void main() {
  testWidgets('renders the default decisions and rule summaries', (
    tester,
  ) async {
    final api = FakePolicyApi(
      rules: [
        policyRule(
          'rule-1',
          scopeType: 'relationship',
          scopeId: 'friendship-1',
          actionCategory: 'messaging',
          decision: 'allow',
          spendLimitCents: 5000,
          quietStart: '22:00',
          quietEnd: '07:00',
        ),
      ],
      scopes: policyScopes(friendships: {'friendship-1': 'Ravi Menon'}),
    );

    await pumpPolicyScreen(tester, api: api);

    expect(find.text('When no rule matches'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text(r'Up to $50.00'), findsOneWidget);
    expect(find.text('Quiet hours 22:00–07:00'), findsOneWidget);
    expect(find.text('Block'), findsOneWidget);
    expect(find.byType(PolicyRuleRow), findsOneWidget);
  });

  testWidgets('filters the rule list and offers a way back', (tester) async {
    final api = FakePolicyApi(
      rules: [policyRule('rule-1', actionCategory: 'messaging')],
    );

    await pumpPolicyScreen(tester, api: api);
    await tester.tap(
      find.descendant(
        of: find.byType(PolicyFilterBar),
        matching: find.text('Purchases'),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('No rules for this action.'), findsOneWidget);

    await tester.scrollUntilVisible(
      find.text('Show all rules'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Show all rules'));
    await tester.pumpAndSettle();

    expect(find.byType(PolicyRuleRow), findsOneWidget);
  });

  testWidgets('offline shows cached rules and disables editing', (
    tester,
  ) async {
    final cache = FakePolicyCache(
      rules: PolicyRulePage(
        items: [policyRule('rule-1', actionCategory: 'scheduling')],
        nextCursor: null,
      ),
      scopes: policyScopes(),
    );

    await pumpPolicyScreen(
      tester,
      cache: cache,
      online: false,
      api: FakePolicyApi(),
    );

    expect(
      find.text(
        'Showing the rules from your last visit. Editing resumes when you reconnect.',
      ),
      findsOneWidget,
    );
    final add = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, 'Add rule'),
    );
    expect(add.onPressed, isNull);
    expect(
      tester.widget<PolicyRuleRow>(find.byType(PolicyRuleRow)).onTap,
      isNull,
    );
  });

  testWidgets('a failed rule read shows an inline retry', (tester) async {
    await pumpPolicyScreen(
      tester,
      api: FakePolicyApi(listFailure: const NetworkFailure()),
    );

    expect(
      find.text('Policy could not load. Check your connection and try again.'),
      findsOneWidget,
    );
    expect(find.text('Try again'), findsOneWidget);
  });

  testWidgets('loading keeps the default card and shows rule skeletons', (
    tester,
  ) async {
    final api = _PendingPolicyApi();
    await pumpPolicyScreen(tester, api: api, settle: false);

    expect(find.byType(DefaultPolicyCard), findsOneWidget);
    expect(find.bySemanticsLabel('Loading policy'), findsOneWidget);
    expect(find.byType(UmbraSkeleton), findsWidgets);

    api.completer.complete(const PolicyRulePage(items: [], nextCursor: null));
    await tester.pumpAndSettle();
  });

  testWidgets('tablet width composes the default card beside the rules', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1024, 768);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final api = FakePolicyApi(
      rules: [policyRule('rule-1', actionCategory: 'messaging')],
    );
    await pumpPolicyScreen(
      tester,
      api: api,
      deviceClass: UmbraDeviceClass.tablet,
    );

    final defaults = tester.getTopLeft(find.byType(DefaultPolicyCard));
    final rules = tester.getTopLeft(find.text('Your rules'));
    expect(defaults.dx, lessThan(rules.dx));
    expect(find.byType(PolicyScreen), findsOneWidget);
  });

  testWidgets('renders the policy canvas in dark mode', (tester) async {
    final api = FakePolicyApi(
      rules: [policyRule('rule-1', actionCategory: 'messaging')],
    );
    await pumpPolicyScreen(tester, api: api, dark: true);

    expect(find.text('When no rule matches'), findsOneWidget);
    expect(find.byType(PolicyRuleRow), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}

class _PendingPolicyApi extends FakePolicyApi {
  final completer = Completer<PolicyRulePage>();

  @override
  Future<PolicyRulePage> listRules({int limit = 100}) => completer.future;
}
