import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import 'support/editor_harness.dart';
import 'support/policy_fakes.dart';

void main() {
  testWidgets('loads an existing rule into the live summary and fields', (
    tester,
  ) async {
    final api = FakePolicyApi(
      rules: [
        policyRule(
          'rule-1',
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

    await pumpRuleEditor(tester, ruleId: 'rule-1', api: api);

    expect(find.text('Ask me first for Purchases'), findsOneWidget);
    expect(find.text('Friend — Ravi Menon'), findsOneWidget);
    expect(find.text('5000'), findsOneWidget);
    expect(
      find.text('This window runs overnight and ends the next day.'),
      findsOneWidget,
    );
    expect(
      find.text('Times use your time zone (Europe/London).'),
      findsOneWidget,
    );
  });

  testWidgets('the decision control updates the summary and saves', (
    tester,
  ) async {
    final api = FakePolicyApi(
      rules: [
        policyRule('rule-1', actionCategory: 'purchases', decision: 'ask'),
      ],
    );

    await pumpRuleEditor(tester, ruleId: 'rule-1', api: api);
    await tester.scrollUntilVisible(
      find.text('Block'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Block'));
    await tester.pumpAndSettle();

    expect(find.text('Block for Purchases'), findsOneWidget);

    await tester.scrollUntilVisible(
      find.text('Save rule'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.widgetWithText(UmbraButton, 'Save rule'));
    await tester.pumpAndSettle();

    expect(find.text('policy-page'), findsOneWidget);
    expect(api.updatedDrafts.single.decision, 'block');
  });

  testWidgets('a new rule keeps Save disabled until a category is chosen', (
    tester,
  ) async {
    await pumpRuleEditor(tester, ruleId: 'new', api: FakePolicyApi());

    expect(find.text('Choose an action to see the rule.'), findsOneWidget);
    expect(
      tester
          .widget<UmbraButton>(find.widgetWithText(UmbraButton, 'Save rule'))
          .onPressed,
      isNull,
    );

    await tester.scrollUntilVisible(
      find.text('Messaging'),
      200,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('Messaging'));
    await tester.pumpAndSettle();

    await tester.scrollUntilVisible(
      find.text('Save rule'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    expect(
      tester
          .widget<UmbraButton>(find.widgetWithText(UmbraButton, 'Save rule'))
          .onPressed,
      isNotNull,
    );
  });

  testWidgets('an invalid quiet time marks the field and disables Save', (
    tester,
  ) async {
    await pumpRuleEditor(
      tester,
      ruleId: 'rule-1',
      api: FakePolicyApi(rules: [policyRule('rule-1')]),
    );

    await tester.scrollUntilVisible(
      fieldWithLabel('Start'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.enterText(fieldWithLabel('Start'), '25:00');
    await tester.pump();

    expect(find.text('Enter both times, or leave both empty.'), findsWidgets);

    await tester.scrollUntilVisible(
      find.text('Save rule'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    expect(
      tester
          .widget<UmbraButton>(find.widgetWithText(UmbraButton, 'Save rule'))
          .onPressed,
      isNull,
    );
  });

  testWidgets('a more specific rule shows the conflict notice', (tester) async {
    final api = FakePolicyApi(
      rules: [
        policyRule('rule-1', actionCategory: 'messaging'),
        policyRule(
          'rule-2',
          scopeType: 'relationship',
          scopeId: 'friendship-1',
          actionCategory: 'messaging',
          decision: 'block',
        ),
      ],
      scopes: policyScopes(friendships: {'friendship-1': 'Ravi Menon'}),
    );

    await pumpRuleEditor(tester, ruleId: 'rule-1', api: api);

    expect(find.text('A more specific rule wins.'), findsOneWidget);
    expect(
      find.text(
        'Ravi Menon is more specific for Messaging. This rule still applies everywhere that one does not.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('a rejected save keeps the values and explains the conflict', (
    tester,
  ) async {
    final api = FakePolicyApi(
      rules: [policyRule('rule-1', actionCategory: 'purchases')],
      writeFailure: const ConflictFailure(),
    );

    await pumpRuleEditor(tester, ruleId: 'rule-1', api: api);
    await tester.scrollUntilVisible(
      find.text('Save rule'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.widgetWithText(UmbraButton, 'Save rule'));
    await tester.pumpAndSettle();

    expect(find.text('A rule already covers this scope.'), findsOneWidget);
    expect(
      find.text('Change the action or the scope, then save again.'),
      findsOneWidget,
    );
  });

  testWidgets('delete asks for confirmation and returns to Policy', (
    tester,
  ) async {
    final api = FakePolicyApi(
      rules: [policyRule('rule-1', actionCategory: 'messaging')],
    );

    await pumpRuleEditor(tester, ruleId: 'rule-1', api: api);
    await tester.scrollUntilVisible(
      find.text('Delete rule'),
      400,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.widgetWithText(UmbraButton, 'Delete rule'));
    await tester.pumpAndSettle();

    expect(find.text('Delete this rule?'), findsOneWidget);

    await tester.tap(
      find.descendant(
        of: find.byType(AlertDialog),
        matching: find.text('Delete rule'),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('policy-page'), findsOneWidget);
    expect(api.deletedIds, contains('rule-1'));
  });

  testWidgets('tablet width and the dark canvas keep the editor readable', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1024, 768);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final api = FakePolicyApi(
      rules: [
        policyRule('rule-1', actionCategory: 'purchases', decision: 'ask'),
      ],
    );

    await pumpRuleEditor(
      tester,
      ruleId: 'rule-1',
      api: api,
      deviceClass: UmbraDeviceClass.tablet,
      dark: true,
    );

    expect(find.text('Ask me first for Purchases'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
