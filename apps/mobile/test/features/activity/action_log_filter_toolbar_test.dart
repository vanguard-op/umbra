import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/activity/presentation/widgets/action_log_filter_sheet.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/activity_fakes.dart';
import 'support/activity_harness.dart';

/// Screen 15's filter action, applied summary, and sheet (FEAT-008,
/// Screen 15): the count in the app bar, the one-line summary with Clear,
/// Apply and Clear all, the no-match copy, the location round trip, and the
/// summary at the narrow device class.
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

  Future<void> openFilters(WidgetTester tester) async {
    await tester.tap(find.byKey(const ValueKey('activity-filter-open')));
    await tester.pumpAndSettle();
  }

  Future<void> chooseInSheet(WidgetTester tester, String key) async {
    final finder = find.byKey(ValueKey(key));
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  Future<void> applySheet(WidgetTester tester) async {
    final finder = find.byKey(const ValueKey('activity-filter-apply'));
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  Future<void> applyStatusAndCategory(WidgetTester tester) async {
    await openFilters(tester);
    await chooseInSheet(tester, 'activity-filter-status-failed');
    await chooseInSheet(tester, 'activity-filter-category-messaging');
    await applySheet(tester);
  }

  testWidgets('the sheet drafts filters and Apply commits all three', (
    tester,
  ) async {
    final matching = activityAction(
      'matching',
      status: 'failed',
      category: 'messaging',
      description: 'Send the revised agenda',
      createdAt: DateTime(2026, 12, 5, 9),
    );
    final other = activityAction(
      'other',
      status: 'executed',
      category: 'scheduling',
      description: 'Book the room',
      createdAt: DateTime(2026, 11, 20, 9),
    );
    final api = FakeActivityApi(actions: [matching, other]);
    final router = await pumpRoutedActionLog(tester, api: api);

    final callsBefore = api.listCalls;
    await openFilters(tester);
    await chooseInSheet(tester, 'activity-filter-status-failed');
    await chooseInSheet(tester, 'activity-filter-category-messaging');
    await chooseInSheet(tester, 'activity-filter-date-today');

    // The draft stays inside the sheet until Apply.
    expect(api.listCalls, callsBefore);
    expect(api.lastStatuses, isEmpty);

    await applySheet(tester);

    expect(api.listCalls, greaterThan(callsBefore));
    expect(api.lastStatuses, containsAll(['failed', 'cancelled']));
    expect(api.lastCategory, 'messaging');
    expect(api.lastFrom, startOfToday);
    expect(api.lastTo, endOfToday);
    expect(router.routerDelegate.currentConfiguration.uri.queryParameters, {
      'status': 'failed',
      'category': 'messaging',
      'range': 'today',
    });
    expect(
      find.text(
        l10n.activityFiltersSummary(
          '${l10n.activityStatusFailed} · '
          '${l10n.threadActionMessaging} · '
          '${l10n.activityFilterDateToday}',
        ),
      ),
      findsOneWidget,
    );
    expect(
      tester
          .widget<Text>(find.byKey(const ValueKey('activity-filter-count')))
          .data,
      '3',
    );
    expect(find.byKey(const ValueKey('activity-filter-clear')), findsOneWidget);
    expect(find.text(matching.action.description), findsOneWidget);
    expect(find.text(other.action.description), findsNothing);
  });

  testWidgets('Clear all in the sheet returns the unfiltered log', (
    tester,
  ) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    final router = await pumpRoutedActionLog(tester, api: api);

    await applyStatusAndCategory(tester);
    expect(
      find.byKey(const ValueKey('activity-filter-summary')),
      findsOneWidget,
    );

    await openFilters(tester);
    await tester.tap(find.byKey(const ValueKey('activity-filter-clear-all')));
    await tester.pumpAndSettle();

    expect(api.lastStatuses, isEmpty);
    expect(api.lastCategory, isNull);
    expect(api.lastFrom, isNull);
    expect(api.lastTo, isNull);
    expect(
      router.routerDelegate.currentConfiguration.uri.queryParameters,
      isEmpty,
    );
    expect(find.byKey(const ValueKey('activity-filter-summary')), findsNothing);
    expect(find.byKey(const ValueKey('activity-filter-count')), findsNothing);
    expect(find.byKey(const ValueKey('activity-filter-clear')), findsNothing);
  });

  testWidgets('the summary Clear removes every applied filter', (tester) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    final router = await pumpRoutedActionLog(tester, api: api);

    await applyStatusAndCategory(tester);
    expect(
      find.byKey(const ValueKey('activity-filter-summary')),
      findsOneWidget,
    );

    await tester.tap(find.byKey(const ValueKey('activity-filter-clear')));
    await tester.pumpAndSettle();

    expect(api.lastStatuses, isEmpty);
    expect(api.lastCategory, isNull);
    expect(
      router.routerDelegate.currentConfiguration.uri.queryParameters,
      isEmpty,
    );
    expect(find.byKey(const ValueKey('activity-filter-summary')), findsNothing);
    expect(find.byKey(const ValueKey('activity-filter-clear')), findsNothing);
  });

  testWidgets('a filtered link restores the count, chips, and request', (
    tester,
  ) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    await pumpRoutedActionLog(
      tester,
      api: api,
      initialLocation: '/activity?status=failed&category=messaging&range=7d',
    );

    expect(api.lastStatuses, containsAll(['failed', 'cancelled']));
    expect(api.lastCategory, 'messaging');
    expect(api.lastFrom, DateTime(now.year, now.month, now.day - 6));
    expect(
      tester
          .widget<Text>(find.byKey(const ValueKey('activity-filter-count')))
          .data,
      '3',
    );
    expect(
      find.byKey(const ValueKey('activity-filter-summary')),
      findsOneWidget,
    );
  });

  testWidgets('a toolbar with no matches names the range and clears', (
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

    await openFilters(tester);
    await chooseInSheet(tester, 'activity-filter-status-failed');
    await chooseInSheet(tester, 'activity-filter-date-today');
    await applySheet(tester);

    expect(find.text(l10n.activityNoMatchHeadline), findsOneWidget);
    expect(
      find.text(l10n.activityNoMatchRangeBody(l10n.activityDateRangeToday)),
      findsOneWidget,
    );

    await tester.tap(find.text(l10n.activityNoMatchClear));
    await tester.pumpAndSettle();

    expect(api.lastFrom, isNull);
    expect(api.lastTo, isNull);
    expect(api.lastStatuses, isEmpty);
    expect(
      router.routerDelegate.currentConfiguration.uri.queryParameters,
      isEmpty,
    );
  });

  testWidgets('the filter sheet composes at mobile and tablet in both themes', (
    tester,
  ) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);
    for (final entry in <(double, Brightness)>[
      (393, Brightness.light),
      (393, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      await pumpRoutedActionLog(
        tester,
        api: api,
        size: Size(entry.$1, 1180),
        brightness: entry.$2,
      );
      await openFilters(tester);

      expect(tester.takeException(), isNull);
      expect(
        find.descendant(
          of: find.byType(ActionLogFilterSheet),
          matching: find.text(l10n.activityFiltersSheetTitle),
        ),
        findsOneWidget,
      );
      expect(
        find.byKey(const ValueKey('activity-filter-status-failed')),
        findsOneWidget,
      );
      expect(
        find.byKey(const ValueKey('activity-filter-category-messaging')),
        findsOneWidget,
      );
      expect(
        find.byKey(const ValueKey('activity-filter-date-today')),
        findsOneWidget,
      );

      await applySheet(tester);
    }
  });

  testWidgets('the sheet stays usable at the largest text scale', (
    tester,
  ) async {
    final api = FakeActivityApi(
      actions: [
        activityAction(
          'action-1',
          status: 'failed',
          description: 'Send the revised agenda',
        ),
      ],
    );
    await pumpRoutedActionLog(
      tester,
      api: api,
      size: const Size(393, 800),
      textScale: 2,
    );

    await openFilters(tester);
    expect(tester.takeException(), isNull);
    await chooseInSheet(tester, 'activity-filter-status-failed');
    await applySheet(tester);

    expect(tester.takeException(), isNull);
    expect(api.lastStatuses, containsAll(['failed', 'cancelled']));
    expect(
      find.byKey(const ValueKey('activity-filter-summary')),
      findsOneWidget,
    );
  });

  testWidgets('the filter summary and count survive 393 across text scales', (
    tester,
  ) async {
    final api = FakeActivityApi(actions: [activityAction('action-1')]);

    for (final scale in <double>[1, 2, 3]) {
      await pumpRoutedActionLog(
        tester,
        api: api,
        size: const Size(393, 800),
        textScale: scale,
        initialLocation: '/activity?status=failed&category=messaging&range=7d',
      );

      expect(tester.takeException(), isNull);
      expect(
        tester
            .widget<Text>(find.byKey(const ValueKey('activity-filter-summary')))
            .maxLines,
        1,
      );
      expect(
        tester
            .widget<Text>(find.byKey(const ValueKey('activity-filter-count')))
            .data,
        '3',
      );
    }
  });
}
