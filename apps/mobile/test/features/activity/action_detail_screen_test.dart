import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/activity/data/activity_models.dart';
import 'package:umbra/features/activity/presentation/action_detail_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/activity_fakes.dart';
import 'support/activity_harness.dart';

class _PendingDetailApi extends FakeActivityApi {
  final _detail = Completer<ActivityAction>();

  @override
  Future<ActivityAction> getAction(String actionId) => _detail.future;
}

ActivityAction purchaseAction({
  String id = 'action-1',
  String status = 'executed',
  bool reversible = true,
  int costCents = 1299,
  List<ActionVersion>? versions,
  String? failureReason,
}) {
  return activityAction(
    id,
    status: status,
    category: 'purchase',
    targetService: 'stripe',
    description: 'Buy the drafting tablet',
    reversible: reversible,
    costCents: costCents,
    merchant: 'Acme Supply',
    versions: versions,
    failureReason: failureReason,
  );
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
      actionId: action.action.id,
      api: FakeActivityApi(
        actions: [action],
        approvals: [
          activityApproval('approval-1', note: 'Go ahead for Thursday.'),
        ],
      ),
    );

    expect(find.text(action.action.description), findsWidgets);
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
  testWidgets('a purchase names the merchant and the charged amount', (
    tester,
  ) async {
    final action = purchaseAction();
    await pumpActionDetail(
      tester,
      actionId: action.action.id,
      api: FakeActivityApi(actions: [action]),
    );

    expect(find.text(l10n.actionDetailServiceStripe), findsOneWidget);
    expect(find.text(l10n.actionDetailServiceNone), findsNothing);
    expect(find.text(l10n.actionDetailParameterMerchant), findsOneWidget);
    expect(find.text('Acme Supply'), findsOneWidget);
    expect(find.text(l10n.actionDetailAmount), findsOneWidget);
    expect(find.text(r'$12.99'), findsOneWidget);
    expect(find.text(l10n.actionDetailParameterCurrency), findsOneWidget);
    expect(find.text('USD'), findsOneWidget);
  });

  testWidgets('a messaging action shows the recipient, subject, and body', (
    tester,
  ) async {
    final action = activityAction(
      'action-1',
      category: 'messaging',
      targetService: 'email',
      description: 'Send the Thursday update',
    );
    await pumpActionDetail(
      tester,
      actionId: action.action.id,
      api: FakeActivityApi(actions: [action]),
    );

    expect(find.text(l10n.actionDetailParameterRecipient), findsOneWidget);
    expect(find.text('ravi@example.com'), findsOneWidget);
    expect(find.text(l10n.actionDetailParameterSubject), findsOneWidget);
    expect(find.text('Thursday planning call'), findsOneWidget);
    expect(find.text(l10n.actionDetailParameterBody), findsOneWidget);
    expect(
      find.text('We moved the call to ten. See you then.'),
      findsOneWidget,
    );
  });

  testWidgets('a scheduling action names the event, times, and people', (
    tester,
  ) async {
    final action = activityAction('action-1');
    await pumpActionDetail(
      tester,
      actionId: action.action.id,
      api: FakeActivityApi(actions: [action]),
    );

    expect(find.text(l10n.actionDetailParameterTitle), findsOneWidget);
    expect(find.text('Move the planning call to ten'), findsWidgets);
    expect(find.text(l10n.actionDetailParameterStarts), findsOneWidget);
    expect(find.text(l10n.actionDetailParameterEnds), findsOneWidget);
    expect(find.text(l10n.actionDetailParameterParticipants), findsOneWidget);
    expect(find.text('ravi@example.com'), findsOneWidget);
    expect(find.text(l10n.actionDetailParameterLocation), findsOneWidget);
    expect(find.text('Studio'), findsOneWidget);
  });

  testWidgets('a data share names the recipient, the data, and the purpose', (
    tester,
  ) async {
    final action = activityAction(
      'action-1',
      category: 'data_share',
      targetService: 'none',
    );
    await pumpActionDetail(
      tester,
      actionId: action.action.id,
      api: FakeActivityApi(actions: [action]),
    );

    expect(find.text(l10n.actionDetailParameterRecipient), findsOneWidget);
    expect(find.text('Ravi Patel'), findsOneWidget);
    expect(find.text(l10n.actionDetailParameterData), findsOneWidget);
    expect(find.text('Preferred meeting times'), findsOneWidget);
    expect(find.text(l10n.actionDetailParameterPurpose), findsOneWidget);
    expect(find.text('Find a time that works for both of you'), findsOneWidget);
  });

  testWidgets('an edited action shows the proposed and approved versions', (
    tester,
  ) async {
    final proposedAt = DateTime.utc(2026, 12, 5, 9);
    final approvedAt = DateTime.utc(2026, 12, 5, 10);
    final versions = [
      activityVersion(
        'proposed',
        versionNumber: 1,
        category: 'purchase',
        description: 'Buy the drafting tablet',
        parameters: const PurchaseParameters(
          merchant: 'Acme Supply',
          amountCents: 1499,
          currency: 'USD',
        ),
        costCents: 1499,
        createdAt: proposedAt,
      ),
      activityVersion(
        'approved',
        versionNumber: 2,
        category: 'purchase',
        description: 'Buy the drafting tablet',
        parameters: const PurchaseParameters(
          merchant: 'Acme Supply',
          amountCents: 1299,
          currency: 'USD',
        ),
        costCents: 1299,
        createdAt: approvedAt,
      ),
    ];
    final action = purchaseAction(versions: versions);
    await pumpActionDetail(
      tester,
      actionId: action.action.id,
      api: FakeActivityApi(actions: [action]),
    );

    await tester.ensureVisible(find.text(l10n.actionDetailVersionsHeading));
    await tester.pumpAndSettle();
    expect(find.text(l10n.actionDetailVersionsHeading), findsOneWidget);
    expect(find.text(l10n.actionDetailVersionProposed), findsOneWidget);
    expect(find.text(l10n.actionDetailVersionApproved), findsOneWidget);
    expect(find.text(r'$14.99'), findsOneWidget);
    expect(find.text(r'$12.99'), findsWidgets);
  });

  testWidgets('an authenticating purchase opens the Stripe step', (
    tester,
  ) async {
    final action = purchaseAction(status: 'authenticating', reversible: false);
    final api = FakeActivityApi(actions: [action]);
    final launcher = FakeActivityBrowserLauncher();
    await pumpActionDetail(
      tester,
      actionId: action.action.id,
      api: api,
      launcher: launcher,
    );

    expect(find.text(l10n.actionDetailAuthHeading), findsOneWidget);
    expect(find.text(l10n.actionDetailAuthBody), findsOneWidget);
    expect(find.text(l10n.actionDetailAuthPendingCharge), findsOneWidget);
    expect(find.text(l10n.activityStatusAuthenticating), findsWidgets);
    expect(find.text(l10n.actionDetailAuthContinue), findsOneWidget);

    await tester.ensureVisible(find.text(l10n.actionDetailAuthContinue));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.actionDetailAuthContinue));
    await tester.pumpAndSettle();

    expect(api.authenticationCalls, 1);
    expect(launcher.opened, ['https://checkout.stripe.test/auth/session']);
    expect(find.text(l10n.actionDetailAuthOpened), findsOneWidget);
    expect(find.text(l10n.actionDetailAuthCheckStatus), findsOneWidget);
  });

  testWidgets('a handoff that cannot open charges nothing and can retry', (
    tester,
  ) async {
    final action = purchaseAction(status: 'authenticating', reversible: false);
    final launcher = FakeActivityBrowserLauncher(opens: false);
    await pumpActionDetail(
      tester,
      actionId: action.action.id,
      api: FakeActivityApi(actions: [action]),
      launcher: launcher,
    );

    await tester.ensureVisible(find.text(l10n.actionDetailAuthContinue));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.actionDetailAuthContinue));
    await tester.pumpAndSettle();

    expect(find.text(l10n.actionDetailAuthFailed), findsOneWidget);
    expect(find.text(l10n.actionDetailAuthOpened), findsNothing);
    expect(find.text(l10n.actionDetailAuthContinue), findsOneWidget);
  });

  testWidgets('a failed purchase names a decline or an abandoned step', (
    tester,
  ) async {
    final action = purchaseAction(status: 'failed', reversible: false);
    await pumpActionDetail(
      tester,
      actionId: action.action.id,
      api: FakeActivityApi(actions: [action]),
    );

    expect(find.text(l10n.actionDetailPurchaseFailedHeadline), findsOneWidget);
    final body = l10n.actionDetailPurchaseFailedBody;
    expect(body, contains('declined'));
    expect(body, contains('authentication'));
    expect(find.text(body), findsOneWidget);
    expect(find.text(l10n.actionDetailRefundHeading), findsNothing);
    expect(find.text(l10n.actionDetailRefundAction), findsNothing);
  });

  testWidgets('a confirmed Stripe challenge moves to executed on re-check', (
    tester,
  ) async {
    final pending = purchaseAction(status: 'authenticating', reversible: false);
    final executed = purchaseAction(status: 'executed', reversible: true);
    final api = FakeActivityApi(actions: [pending]);
    await pumpActionDetail(tester, actionId: pending.action.id, api: api);

    api.detail = executed;
    await tester.ensureVisible(find.text(l10n.actionDetailAuthContinue));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.actionDetailAuthContinue));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.actionDetailAuthCheckStatus));
    await tester.pumpAndSettle();

    expect(find.text(l10n.actionDetailAuthHeading), findsNothing);
    expect(find.text(l10n.activityStatusExecuted), findsWidgets);
  });

  testWidgets(
    'a refunded purchase says the refund went to the payment method',
    (tester) async {
      final action = purchaseAction(status: 'undone', reversible: false);
      await pumpActionDetail(
        tester,
        actionId: action.action.id,
        api: FakeActivityApi(actions: [action]),
      );

      expect(find.text(l10n.actionDetailRefunded), findsOneWidget);
      expect(find.text(l10n.actionDetailRefundAction), findsNothing);
    },
  );

  testWidgets('a non-refundable purchase explains the merchant path', (
    tester,
  ) async {
    final action = purchaseAction(reversible: false);
    await pumpActionDetail(
      tester,
      actionId: action.action.id,
      api: FakeActivityApi(actions: [action]),
    );

    expect(find.text(l10n.actionDetailRefundUnavailable), findsOneWidget);
    expect(
      find.text(l10n.actionDetailRefundManualPath('Acme Supply')),
      findsOneWidget,
    );
    expect(find.text(l10n.actionDetailRefundAction), findsNothing);
    expect(find.text(l10n.actionDetailUndo), findsNothing);
  });

  testWidgets('refunding a purchase confirms the amount and reports success', (
    tester,
  ) async {
    final action = purchaseAction();
    final api = FakeActivityApi(actions: [action]);
    await pumpActionDetail(tester, actionId: action.action.id, api: api);

    expect(find.text(l10n.actionDetailRefundHeading), findsOneWidget);
    await tester.ensureVisible(find.text(l10n.actionDetailRefundAction));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.actionDetailRefundAction));
    await tester.pumpAndSettle();

    expect(find.text(l10n.actionDetailRefundTitle), findsOneWidget);
    expect(find.text(l10n.actionDetailRefundBody(r'$12.99')), findsWidgets);

    await tester.tap(
      find.widgetWithText(TextButton, l10n.actionDetailRefundConfirm),
    );
    await tester.pumpAndSettle();

    expect(api.undoCalls, 1);
    expect(find.text(l10n.actionDetailRefundSucceeded), findsOneWidget);
    expect(find.text(l10n.activityStatusUndone), findsOneWidget);
  });
  testWidgets(
    'every purchase and edited state composes at each device and theme',
    (tester) async {
      final proposedAt = DateTime.utc(2026, 12, 5, 9);
      final approvedAt = DateTime.utc(2026, 12, 5, 10);
      final editedVersions = [
        activityVersion(
          'proposed',
          versionNumber: 1,
          category: 'purchase',
          parameters: const PurchaseParameters(
            merchant: 'Acme Supply',
            amountCents: 1499,
            currency: 'USD',
          ),
          costCents: 1499,
          createdAt: proposedAt,
        ),
        activityVersion(
          'approved',
          versionNumber: 2,
          category: 'purchase',
          parameters: const PurchaseParameters(
            merchant: 'Acme Supply',
            amountCents: 1299,
            currency: 'USD',
          ),
          costCents: 1299,
          createdAt: approvedAt,
        ),
      ];
      final states = [
        purchaseAction(),
        purchaseAction(status: 'authenticating', reversible: false),
        purchaseAction(status: 'failed', reversible: false),
        purchaseAction(status: 'undone', reversible: false),
        purchaseAction(reversible: false),
        purchaseAction(versions: editedVersions),
      ];
      for (final state in states) {
        for (final entry in <(double, Brightness)>[
          (390, Brightness.light),
          (390, Brightness.dark),
          (834, Brightness.light),
          (834, Brightness.dark),
        ]) {
          await pumpActionDetail(
            tester,
            actionId: state.action.id,
            api: FakeActivityApi(actions: [state]),
            size: Size(entry.$1, 1180),
            brightness: entry.$2,
          );
          expect(tester.takeException(), isNull);
          expect(find.byType(ActionDetailScreen), findsOneWidget);
        }
      }
    },
  );

  testWidgets('a failed action shows the plain-language failure reason', (
    tester,
  ) async {
    final declined = purchaseAction(
      status: 'failed',
      reversible: false,
      failureReason: 'Your card was declined. Nothing was charged.',
    );
    await pumpActionDetail(
      tester,
      actionId: declined.action.id,
      api: FakeActivityApi(actions: [declined]),
    );

    expect(
      find.text('Your card was declined. Nothing was charged.'),
      findsOneWidget,
    );
  });

  testWidgets('an abandoned authentication names the step in the reason', (
    tester,
  ) async {
    final abandoned = purchaseAction(
      status: 'failed',
      reversible: false,
      failureReason: 'The authentication step was abandoned or expired. Nothing was charged.',
    );
    await pumpActionDetail(
      tester,
      actionId: abandoned.action.id,
      api: FakeActivityApi(actions: [abandoned]),
    );

    expect(
      find.text(
        'The authentication step was abandoned or expired. Nothing was charged.',
      ),
      findsOneWidget,
    );
  });
}
