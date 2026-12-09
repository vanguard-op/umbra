import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/policy/presentation/policy_rule_editor_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/editor_harness.dart';
import 'support/policy_fakes.dart';

Finder fieldWithLabel(String label) => find.byWidgetPredicate(
  (widget) => widget is TextField && widget.decoration?.labelText == label,
);

Finder buttonWith(String label) => find.widgetWithText(UmbraButton, label);

/// Scrolls the Applies-to field into view and opens its sheet.
Future<void> openScopeSheet(WidgetTester tester, AppLocalizations l10n) async {
  final field = find
      .ancestor(
        of: find.text(l10n.ruleEditorScopeLabel),
        matching: find.byType(InkWell),
      )
      .first;
  await tester.ensureVisible(field);
  await tester.pumpAndSettle();
  await tester.tap(field);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('the scope sheet lists the groups and a New group action', (
    tester,
  ) async {
    final api = FakePolicyApi(
      scopes: policyScopes(groups: {'g1': 'Family', 'g2': 'Neighbours'}),
    );
    await pumpRuleEditor(tester, ruleId: 'new', api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(PolicyRuleEditorScreen)),
    );
    await openScopeSheet(tester, l10n);

    expect(find.text(l10n.ruleEditorScopeGroup('Family')), findsOneWidget);
    expect(find.text(l10n.ruleEditorScopeGroup('Neighbours')), findsOneWidget);
    expect(find.text(l10n.ruleEditorScopeNewGroup), findsOneWidget);
  });

  testWidgets('no groups points at creating one from the scope sheet', (
    tester,
  ) async {
    final api = FakePolicyApi();
    await pumpRuleEditor(tester, ruleId: 'new', api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(PolicyRuleEditorScreen)),
    );
    await openScopeSheet(tester, l10n);

    expect(find.text(l10n.ruleEditorScopeNoGroups), findsOneWidget);
    expect(find.text(l10n.ruleEditorScopeNewGroup), findsOneWidget);
  });

  testWidgets('a populated group does not claim it governs no one', (
    tester,
  ) async {
    final api = FakePolicyApi(
      scopes: policyScopes(groups: {'g1': 'Family'}),
      nonEmptyGroups: {'g1'},
    );
    await pumpRuleEditor(tester, ruleId: 'new', api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(PolicyRuleEditorScreen)),
    );
    await openScopeSheet(tester, l10n);
    await tester.tap(find.text(l10n.ruleEditorScopeGroup('Family')));
    await tester.pumpAndSettle();

    expect(find.text(l10n.ruleEditorSummaryEmptyGroup), findsNothing);
  });

  testWidgets('New group creates a group and returns it selected', (
    tester,
  ) async {
    final api = FakePolicyApi();
    await pumpRuleEditor(tester, ruleId: 'new', api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(PolicyRuleEditorScreen)),
    );
    await openScopeSheet(tester, l10n);
    await tester.tap(find.text(l10n.ruleEditorScopeNewGroup));
    await tester.pumpAndSettle();

    expect(find.text(l10n.friendGroupsNameSheetTitle), findsOneWidget);
    await tester.enterText(
      fieldWithLabel(l10n.friendGroupsNameLabel),
      'Neighbours',
    );
    await tester.pump();
    await tester.tap(buttonWith(l10n.friendGroupsSave));
    await tester.pumpAndSettle();

    expect(api.createdGroupNames, ['Neighbours']);
    expect(find.text(l10n.ruleEditorGroupCreated), findsOneWidget);
    expect(find.text(l10n.ruleEditorScopeGroup('Neighbours')), findsOneWidget);
    expect(find.text(l10n.ruleEditorSummaryEmptyGroup), findsOneWidget);

    await tester.ensureVisible(find.text(l10n.policyCategoryMessaging));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.policyCategoryMessaging));
    await tester.pumpAndSettle();
    final save = buttonWith(l10n.ruleEditorSave);
    await tester.ensureVisible(save);
    await tester.pumpAndSettle();
    await tester.tap(save);
    await tester.pumpAndSettle();

    expect(api.createdDrafts, hasLength(1));
    expect(api.createdDrafts.single.scopeType, 'group');
    expect(api.createdDrafts.single.scopeId, 'group-1');
  });
}
