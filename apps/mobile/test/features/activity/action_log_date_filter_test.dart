import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/intl.dart';
import 'package:umbra/features/activity/data/activity_models.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/activity_fakes.dart';
import 'support/activity_harness.dart';

/// Screen 15 Date range filter and No matches state (FEAT-008): each preset,
/// the custom picker, the C-001 from/to parameters, the range in the location,
/// and the no-match copy that names it.
void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  final now = activityTestNow.toLocal();
  final startOfToday = DateTime(now.year, now.month, now.day);
  final endOfToday = DateTime(
    now.year,
    now.month,
    now.day + 1,
  ).subtract(const Duration(microseconds: 1));

  Future<void> tapFilter(WidgetTester tester, String label) async {
    final finder = find.text(label);
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  testWidgets('Today requests the local day and only its actions', (
    tester,
  ) async {
    final inside = activityAction(
      'inside',
      description: 'Booked the room',
      createdAt: DateTime(2026, 12, 5, 9),
    );
    final outside = activityAction(
      'outside',
      description: 'Sent the old agenda',
      createdAt: DateTime(2026, 11, 28, 9),
    );
    final api = FakeActivityApi(actions: [inside, outside]);
    final router = await pumpRoutedActionLog(tester, api: api);

    expect(api.lastFrom, isNull);
    expect(api.lastTo, isNull);

    await tapFilter(tester, l10n.activityFilterDateToday);

    expect(api.lastFrom, startOfToday);
    expect(api.lastTo, endOfToday);
    expect(find.text('Booked the room'), findsOneWidget);
    expect(find.text('Sent the old agenda'), findsNothing);
    expect(router.routerDelegate.currentConfiguration.uri.queryParameters, {
      'range': 'today',
    });
  });

  testWidgets('Last 7 days and Last 30 days request their calendar windows', (
    tester,
  ) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    await pumpRoutedActionLog(tester, api: api);

    await tapFilter(tester, l10n.activityFilterDateLast7);

    expect(api.lastFrom, DateTime(now.year, now.month, now.day - 6));
    expect(api.lastTo, endOfToday);

    await tapFilter(tester, l10n.activityFilterDateLast30);

    expect(api.lastFrom, DateTime(now.year, now.month, now.day - 29));
    expect(api.lastTo, endOfToday);
  });

  testWidgets('All time drops the bounds and the range from the location', (
    tester,
  ) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    final router = await pumpRoutedActionLog(tester, api: api);

    await tapFilter(tester, l10n.activityFilterDateToday);
    expect(api.lastFrom, isNotNull);

    await tapFilter(tester, l10n.activityFilterDateAll);

    expect(api.lastFrom, isNull);
    expect(api.lastTo, isNull);
    expect(
      router.routerDelegate.currentConfiguration.uri.queryParameters,
      isEmpty,
    );
  });

  testWidgets('a custom range applies the picked start and end dates', (
    tester,
  ) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    final router = await pumpRoutedActionLog(tester, api: api);

    await tapFilter(tester, l10n.activityFilterDateCustom);

    final dialog = find.byType(DateRangePickerDialog);
    expect(dialog, findsOneWidget);
    expect(find.text(l10n.activityFilterDatePickerTitle), findsOneWidget);

    // The picker opens on the fixed clock's December with today selected, so
    // tapping the first and third starts a fresh range there.
    await tester.tap(
      find.descendant(of: dialog, matching: find.text('1')).first,
    );
    await tester.pumpAndSettle();
    await tester.tap(
      find.descendant(of: dialog, matching: find.text('3')).first,
    );
    await tester.pumpAndSettle();
    await tester.tap(
      find.descendant(
        of: dialog,
        matching: find.text(l10n.activityFilterDatePickerApply),
      ),
    );
    await tester.pumpAndSettle();

    expect(api.lastFrom, DateTime(now.year, now.month, 1));
    expect(
      api.lastTo,
      DateTime(
        now.year,
        now.month,
        4,
      ).subtract(const Duration(microseconds: 1)),
    );
    expect(router.routerDelegate.currentConfiguration.uri.queryParameters, {
      'range': 'custom',
      'start': '2026-12-01',
      'end': '2026-12-03',
    });
    expect(
      find.text(
        l10n.activityFilterDateCustomRange(
          DateFormat.MMMd(l10n.localeName).format(DateTime(2026, 12, 1)),
          DateFormat.MMMd(l10n.localeName).format(DateTime(2026, 12, 3)),
        ),
      ),
      findsOneWidget,
    );
  });

  testWidgets('a range with no actions names it and offers Clear filters', (
    tester,
  ) async {
    final api = FakeActivityApi(
      actions: [
        activityAction(
          'old',
          description: 'Sent the old agenda',
          createdAt: DateTime(2026, 11, 2, 9),
        ),
      ],
    );
    final router = await pumpRoutedActionLog(tester, api: api);

    await tapFilter(tester, l10n.activityFilterDateToday);

    expect(find.text(l10n.activityNoMatchHeadline), findsOneWidget);
    expect(
      find.text(l10n.activityNoMatchRangeBody(l10n.activityDateRangeToday)),
      findsOneWidget,
    );
    expect(find.text(l10n.activityNoMatchClear), findsOneWidget);

    await tester.tap(find.text(l10n.activityNoMatchClear));
    await tester.pumpAndSettle();

    expect(api.lastFrom, isNull);
    expect(api.lastTo, isNull);
    expect(
      router.routerDelegate.currentConfiguration.uri.queryParameters,
      isEmpty,
    );
    expect(find.text('Sent the old agenda'), findsOneWidget);
  });

  testWidgets('the range combines with the status and category filters', (
    tester,
  ) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    await pumpRoutedActionLog(tester, api: api);

    await tapFilter(tester, l10n.activityStatusFailed);
    await tapFilter(tester, l10n.activityFilterDateLast7);

    expect(api.lastStatuses, containsAll(['failed', 'cancelled']));
    expect(api.lastFrom, DateTime(now.year, now.month, now.day - 6));
    expect(api.lastTo, endOfToday);
  });

  testWidgets('a filtered link restores its range on open', (tester) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    await pumpRoutedActionLog(
      tester,
      api: api,
      initialLocation: '/activity?range=custom&start=2026-11-20&end=2026-11-22',
    );

    expect(api.lastFrom, DateTime(2026, 11, 20));
    expect(
      api.lastTo,
      DateTime(2026, 11, 23).subtract(const Duration(microseconds: 1)),
    );
    expect(
      find.text(
        l10n.activityFilterDateCustomRange(
          DateFormat.MMMd(l10n.localeName).format(DateTime(2026, 11, 20)),
          DateFormat.MMMd(l10n.localeName).format(DateTime(2026, 11, 22)),
        ),
      ),
      findsOneWidget,
    );
  });

  testWidgets('a preset link restores its range on open', (tester) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    await pumpRoutedActionLog(
      tester,
      api: api,
      initialLocation: '/activity?range=30d',
    );

    expect(api.lastFrom, DateTime(now.year, now.month, now.day - 29));
    expect(api.lastTo, endOfToday);
    expect(
      find.byWidgetPredicate(
        (widget) =>
            widget is Semantics &&
            widget.properties.selected == true &&
            widget.properties.label == l10n.activityFilterDateLast30,
      ),
      findsOneWidget,
    );
  });

  testWidgets('an offline cached list keeps the applied date range', (
    tester,
  ) async {
    final inside = activityAction(
      'inside',
      description: 'Booked the room',
      createdAt: DateTime(2026, 12, 5, 9),
    );
    final outside = activityAction(
      'outside',
      description: 'Sent the old agenda',
      createdAt: DateTime(2026, 11, 28, 9),
    );
    await pumpRoutedActionLog(
      tester,
      online: false,
      initialLocation: '/activity?range=today',
      cache: FakeActivityCache(
        page: ActivityActionPage(items: [inside, outside], nextCursor: null),
      ),
    );

    expect(find.text(l10n.activityOffline), findsOneWidget);
    expect(find.text('Booked the room'), findsOneWidget);
    expect(find.text('Sent the old agenda'), findsNothing);
  });

  testWidgets('the date row composes at mobile and tablet in both themes', (
    tester,
  ) async {
    for (final entry in <(double, Brightness)>[
      (390, Brightness.light),
      (390, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      final api = FakeActivityApi(actions: [activityAction('action-1')]);
      await pumpRoutedActionLog(
        tester,
        api: api,
        size: Size(entry.$1, 1180),
        brightness: entry.$2,
      );

      await tapFilter(tester, l10n.activityFilterDateLast30);

      expect(tester.takeException(), isNull);
      expect(api.lastFrom, DateTime(now.year, now.month, now.day - 29));
      expect(find.text(l10n.activityFilterDateCustom), findsOneWidget);
    }
  });
}
