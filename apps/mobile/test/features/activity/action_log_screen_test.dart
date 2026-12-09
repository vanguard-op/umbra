import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/activity/data/activity_models.dart';
import 'package:umbra/features/activity/presentation/action_log_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/activity_fakes.dart';
import 'support/activity_harness.dart';

class _PendingActivityApi extends FakeActivityApi {
  final _page = Completer<ActivityActionPage>();

  @override
  Future<ActivityActionPage> listActions({
    List<String> statuses = const [],
    String? category,
    DateTime? from,
    DateTime? to,
    String? cursor,
    int limit = 100,
  }) => _page.future;
}

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  testWidgets('the most recent status owns the first view', (tester) async {
    final newest = activityAction(
      'action-new',
      description: 'Book the room for Thursday',
      status: 'failed',
      createdAt: activityTestNow.subtract(const Duration(minutes: 5)),
    );
    final older = activityAction(
      'action-old',
      description: 'Send the agenda',
      status: 'executed',
      createdAt: activityTestNow.subtract(const Duration(hours: 3)),
    );
    await pumpActionLog(tester, api: FakeActivityApi(actions: [newest, older]));

    expect(find.text(l10n.activityLatestLabel), findsOneWidget);
    expect(find.text(newest.action.description), findsOneWidget);
    expect(find.text(l10n.activityStatusFailed), findsWidgets);
    expect(find.text(l10n.activityEarlierHeading), findsOneWidget);
    expect(
      tester.getTopLeft(find.text(newest.action.description)).dy,
      lessThan(tester.getTopLeft(find.text(older.action.description)).dy),
    );
  });

  testWidgets('loading shows the lead-card skeleton and row badges', (
    tester,
  ) async {
    await pumpActionLog(tester, api: _PendingActivityApi(), settle: false);

    expect(find.bySemanticsLabel(l10n.loadingLabel), findsOneWidget);
    expect(find.text(l10n.activityLatestLabel), findsNothing);
  });

  testWidgets('an empty log explains itself and links Home', (tester) async {
    await pumpActionLog(tester);

    expect(find.text(l10n.activityEmptyHeadline), findsOneWidget);
    expect(find.text(l10n.activityEmptyAction), findsOneWidget);
  });

  testWidgets('a failed read keeps its inline retry', (tester) async {
    final api = FakeActivityApi(listFailure: const NetworkFailure());
    await pumpActionLog(tester, api: api);

    expect(find.text(l10n.activityLoadError), findsOneWidget);
    expect(find.text(l10n.retryLabel), findsOneWidget);

    final before = api.listCalls;
    await tester.tap(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();
    expect(api.listCalls, greaterThan(before));
  });

  testWidgets('a status filter with no result shows the no-match state', (
    tester,
  ) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    await pumpActionLog(tester, api: api);

    await tester.tap(find.byKey(const ValueKey('activity-filter-open')));
    await tester.pumpAndSettle();
    await tester.tap(
      find.byKey(const ValueKey('activity-filter-status-failed')),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('activity-filter-apply')));
    await tester.pumpAndSettle();

    expect(api.lastStatuses, containsAll(['failed', 'cancelled']));
    expect(find.text(l10n.activityNoMatchHeadline), findsOneWidget);
    expect(find.text(l10n.activityNoMatchClear), findsOneWidget);
  });

  testWidgets('search narrower than the page shows the no-match state', (
    tester,
  ) async {
    await pumpActionLog(
      tester,
      api: FakeActivityApi(actions: [activityAction('action-1')]),
    );

    await tester.tap(find.byTooltip(l10n.activitySearchLabel));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'unfindable');
    await tester.pumpAndSettle();

    expect(find.text(l10n.activityNoMatchHeadline), findsOneWidget);
  });

  testWidgets('offline shows the cached list with a stale notice', (
    tester,
  ) async {
    final cached = activityAction('action-cached', status: 'executed');
    await pumpActionLog(
      tester,
      online: false,
      cache: FakeActivityCache(
        page: ActivityActionPage(items: [cached], nextCursor: null),
      ),
    );

    expect(find.text(l10n.activityOffline), findsOneWidget);
    expect(find.text(cached.action.description), findsOneWidget);
  });

  testWidgets('a long description truncates without losing the status', (
    tester,
  ) async {
    final long = activityAction(
      'action-long',
      description: List.filled(
        30,
        'A deliberately long action description',
      ).join(' '),
      status: 'executed',
    );
    await pumpActionLog(
      tester,
      api: FakeActivityApi(actions: [long]),
      textScale: 2,
    );

    expect(tester.takeException(), isNull);
    expect(find.text(l10n.activityStatusExecuted), findsWidgets);
  });

  testWidgets('the log composes at mobile and tablet in both themes', (
    tester,
  ) async {
    final api = FakeActivityApi(
      actions: [
        activityAction('action-1', description: 'Send the agenda'),
        activityAction('action-2', status: 'undone'),
      ],
    );
    for (final entry in <(double, Brightness)>[
      (390, Brightness.light),
      (390, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      await pumpActionLog(
        tester,
        api: api,
        size: Size(entry.$1, 1180),
        brightness: entry.$2,
      );
      expect(tester.takeException(), isNull);
      expect(find.text(l10n.activityLatestLabel), findsOneWidget);
      expect(find.byType(ActionLogScreen), findsOneWidget);
    }
  });
  testWidgets('an edited action carries the edited marker', (tester) async {
    final edited = activityAction(
      'action-edited',
      description: 'Buy the drafting tablet',
      category: 'purchase',
      targetService: 'stripe',
      costCents: 1299,
      versions: [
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
          createdAt: DateTime.utc(2026, 12, 5, 10),
        ),
      ],
    );
    await pumpActionLog(tester, api: FakeActivityApi(actions: [edited]));

    expect(find.text(l10n.activityEditedMarker), findsOneWidget);
  });

  testWidgets('an unedited action has no edited marker', (tester) async {
    await pumpActionLog(
      tester,
      api: FakeActivityApi(actions: [activityAction('action-1')]),
    );

    expect(find.text(l10n.activityEditedMarker), findsNothing);
  });
}
