import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/activity/presentation/action_detail_screen.dart';
import 'package:umbra/features/home/data/home_models.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/activity_fakes.dart';
import 'support/activity_harness.dart';

class _PendingDetailApi extends FakeActivityApi {
  final _detail = Completer<ActionEntity>();

  @override
  Future<ActionEntity> getAction(String actionId) => _detail.future;
}

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  testWidgets('the result and the undo control own the screen', (tester) async {
    final action = activityAction(
      'action-1',
      description: 'Book the room for Thursday',
      externalReference: 'evt-42',
      costCents: 1200,
    );
    await pumpActionDetail(
      tester,
      actionId: action.id,
      api: FakeActivityApi(
        actions: [action],
        approvals: [
          activityApproval('approval-1', note: 'Go ahead for Thursday.'),
        ],
      ),
    );

    expect(find.text(action.description), findsOneWidget);
    expect(find.text(l10n.actionDetailUndo), findsOneWidget);
    expect(find.text(l10n.actionDetailPolicyHeading), findsOneWidget);
    expect(find.text('Go ahead for Thursday.'), findsOneWidget);
    expect(find.text('evt-42'), findsOneWidget);
  });

  testWidgets('loading shows skeleton cards and a disabled undo', (
    tester,
  ) async {
    await pumpActionDetail(
      tester,
      actionId: 'action-1',
      api: _PendingDetailApi(),
      settle: false,
    );

    expect(find.bySemanticsLabel(l10n.actionDetailLoading), findsOneWidget);
    expect(find.text(l10n.actionDetailUndo), findsOneWidget);
  });

  testWidgets('a missing action offers the activity log', (tester) async {
    await pumpActionDetail(tester, actionId: 'missing');

    expect(find.text(l10n.actionDetailNotFound), findsOneWidget);
    expect(find.text(l10n.actionDetailOpenLog), findsOneWidget);
  });

  testWidgets('a failed read keeps an inline retry', (tester) async {
    final api = FakeActivityApi(detailFailure: const NetworkFailure());
    await pumpActionDetail(tester, actionId: 'action-1', api: api);

    expect(find.text(l10n.actionDetailLoadError), findsOneWidget);
    final before = api.detailCalls;
    await tester.tap(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();
    expect(api.detailCalls, greaterThan(before));
  });

  testWidgets('a failed approval read leaves the result usable', (
    tester,
  ) async {
    await pumpActionDetail(
      tester,
      actionId: 'action-1',
      api: FakeActivityApi(
        actions: [activityAction('action-1')],
        approvalsFailure: const NetworkFailure(),
      ),
    );

    expect(find.text(l10n.actionDetailApprovalsError), findsOneWidget);
    expect(find.text(l10n.actionDetailUndo), findsOneWidget);
  });

  testWidgets('an undo confirms, submits, and reports success', (tester) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    await pumpActionDetail(tester, actionId: 'action-1', api: api);

    await tester.ensureVisible(find.text(l10n.actionDetailUndo));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.actionDetailUndo));
    await tester.pumpAndSettle();
    expect(find.text(l10n.actionDetailUndoTitle), findsOneWidget);

    await tester.tap(
      find.widgetWithText(TextButton, l10n.actionDetailUndoConfirm),
    );
    await tester.pumpAndSettle();

    expect(api.undoCalls, 1);
    expect(find.text(l10n.actionDetailUndoSucceeded), findsOneWidget);
    expect(find.text(l10n.actionDetailUndo), findsNothing);
    expect(find.text(l10n.activityStatusUndone), findsOneWidget);
  });

  testWidgets('a rejected undo keeps the action and shows recovery', (
    tester,
  ) async {
    final api = FakeActivityApi(
      actions: [activityAction('action-1')],
      undoFailure: const ConflictFailure(),
    );
    await pumpActionDetail(tester, actionId: 'action-1', api: api);

    await tester.ensureVisible(find.text(l10n.actionDetailUndo));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.actionDetailUndo));
    await tester.pumpAndSettle();
    await tester.tap(
      find.widgetWithText(TextButton, l10n.actionDetailUndoConfirm),
    );
    await tester.pumpAndSettle();

    expect(find.text(l10n.actionDetailUndoFailed), findsOneWidget);
    expect(
      find.text(
        l10n.actionDetailUndoRecovery(l10n.actionDetailServiceCalendar),
      ),
      findsOneWidget,
    );
    expect(find.text(l10n.activityStatusExecuted), findsOneWidget);
  });

  testWidgets('a non-reversible action explains the manual path', (
    tester,
  ) async {
    await pumpActionDetail(
      tester,
      actionId: 'action-1',
      api: FakeActivityApi(
        actions: [activityAction('action-1', reversible: false)],
      ),
    );

    expect(find.text(l10n.actionDetailUndoUnavailable), findsOneWidget);
    expect(
      find.text(l10n.actionDetailManualPath(l10n.actionDetailServiceCalendar)),
      findsOneWidget,
    );
    expect(find.text(l10n.actionDetailUndo), findsNothing);
  });

  testWidgets('the detail composes at mobile and tablet in both themes', (
    tester,
  ) async {
    for (final entry in <(double, Brightness)>[
      (390, Brightness.light),
      (390, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      await pumpActionDetail(
        tester,
        actionId: 'action-1',
        api: FakeActivityApi(
          actions: [activityAction('action-1')],
          approvals: [activityApproval('approval-1')],
        ),
        size: Size(entry.$1, 1180),
        brightness: entry.$2,
      );
      expect(tester.takeException(), isNull);
      expect(find.byType(ActionDetailScreen), findsOneWidget);
    }
  });

  testWidgets('the detail survives the largest text scale', (tester) async {
    await pumpActionDetail(
      tester,
      actionId: 'action-1',
      api: FakeActivityApi(
        actions: [
          activityAction(
            'action-1',
            description: 'Book the room for the planning call on Thursday',
            externalReference: 'evt-42',
          ),
        ],
        approvals: [activityApproval('approval-1', note: 'Go ahead.')],
      ),
      textScale: 2,
    );

    expect(tester.takeException(), isNull);
    expect(find.text(l10n.actionDetailUndo), findsOneWidget);
  });
}
