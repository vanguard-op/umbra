import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/activity/data/activity_models.dart';
import 'package:umbra/features/activity/presentation/activity_format.dart';
import 'package:umbra/features/activity/presentation/widgets/action_row.dart';
import 'package:umbra/features/home/presentation/home_format.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/activity_fakes.dart';
import 'support/activity_harness.dart';

/// The phone width the overflow was reported at.
const _viewport = Size(393, 852);

/// The newest action, carrying the widest content the row can hold: a wrapped
/// status label, a long description, every metadata chip, and an amount.
ActivityAction _newest() {
  return activityAction(
    'action-newest',
    description:
        'Reschedule the quarterly planning review with the design and '
        'engineering leads',
    status: 'authenticating',
    category: 'purchase',
    riskLevel: 'high',
    costCents: 123456789,
    merchant: 'A very long merchant name cooperative',
    currency: 'USD',
    createdAt: activityTestNow.subtract(const Duration(minutes: 4)),
  );
}

/// An older row, so Screen 15 renders both row variants.
ActivityAction _older() {
  return activityAction(
    'action-older',
    description:
        'Send the updated retention memo to the operations partner group',
    status: 'cancelled',
    category: 'messaging',
    createdAt: activityTestNow.subtract(const Duration(hours: 5)),
  );
}

DateTime _at(ActivityAction record) =>
    record.action.executedAt ?? record.action.createdAt;

/// Asserts every match of [finder] is painted inside the viewport width.
///
/// A render overflow throws on its own; this also catches the silent variant
/// where a child spills past the edge of the phone (branding.md Accessibility).
void _expectFitsWidth(WidgetTester tester, Finder finder, String reason) {
  expect(finder, findsWidgets, reason: reason);
  for (final element in finder.evaluate()) {
    final box = element.renderObject! as RenderBox;
    final origin = box.localToGlobal(Offset.zero);
    expect(origin.dx, greaterThanOrEqualTo(0), reason: reason);
    expect(
      origin.dx + box.size.width,
      lessThanOrEqualTo(_viewport.width + 0.5),
      reason: reason,
    );
  }
}

Future<void> _pumpScreen(
  WidgetTester tester, {
  required double textScale,
}) async {
  await pumpActionLog(
    tester,
    api: FakeActivityApi(actions: [_newest(), _older()]),
    size: _viewport,
    textScale: textScale,
  );
}

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  for (final scale in [2.0, 3.0]) {
    testWidgets('Screen 15 rows fit at ${scale}x text scale', (tester) async {
      final newest = _newest();
      final older = _older();
      await _pumpScreen(tester, textScale: scale);

      expect(tester.takeException(), isNull);

      // The newest action's status stays on the row, above the description, so
      // the status is still the first thing the owner reads (Screen 15 Visual
      // Focus).
      final badge = find.text(actionStatusLabel(l10n, newest.action.status));
      expect(badge, findsOneWidget);
      expect(
        tester.getTopLeft(badge).dy,
        lessThan(tester.getTopLeft(find.text(newest.action.description)).dy),
      );
      _expectFitsWidth(tester, badge, 'status badge at ${scale}x');

      // Both descriptions stay readable: the lead card wraps its title and the
      // older row truncates to two lines.
      _expectFitsWidth(
        tester,
        find.text(newest.action.description),
        'lead title at ${scale}x',
      );
      _expectFitsWidth(
        tester,
        find.text(older.action.description),
        'row title at ${scale}x',
      );

      // The metadata chips wrap instead of running off the card.
      final metadata = [
        actionCategoryLabel(l10n, newest.action.category),
        approvalRiskLabel(l10n, newest.action.riskLevel),
        actionAmountLabel(l10n, newest),
      ];
      for (final label in metadata) {
        _expectFitsWidth(
          tester,
          find.text(label),
          'metadata "$label" at ${scale}x',
        );
      }

      // The timestamp of each action stays on the screen.
      final newestTime = relativePast(l10n, _at(newest), activityTestNow);
      final olderTime = relativePast(l10n, _at(older), activityTestNow);
      expect(find.text(newestTime), findsOneWidget);
      expect(find.text(olderTime), findsOneWidget);
      _expectFitsWidth(
        tester,
        find.text(olderTime),
        'row timestamp at ${scale}x',
      );
    });
  }

  for (final scale in [2.0, 3.0]) {
    testWidgets('the log row keeps its tap target at ${scale}x', (
      tester,
    ) async {
      var opened = 0;
      setActivityViewport(tester, size: _viewport);
      await tester.pumpWidget(
        activityApp(
          Scaffold(
            body: SafeArea(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: ActionLogRow(
                  record: _older(),
                  now: activityTestNow,
                  onOpen: () => opened++,
                ),
              ),
            ),
          ),
          theme: activityTheme(Brightness.light, _viewport.width),
          textScale: scale,
        ),
      );
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      // branding.md Accessibility: touch targets are at least 44x44.
      expect(
        tester.getSize(find.byType(ActionLogRow)).height,
        greaterThanOrEqualTo(44),
      );

      await tester.tap(find.byType(ActionLogRow));
      await tester.pump();
      expect(opened, 1);
    });
  }

  testWidgets('the lead card keeps its tap target at 3x text scale', (
    tester,
  ) async {
    var opened = 0;
    setActivityViewport(tester, size: _viewport);
    await tester.pumpWidget(
      activityApp(
        Scaffold(
          body: SafeArea(
            child: SingleChildScrollView(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: ActionLeadCard(
                  record: _newest(),
                  now: activityTestNow,
                  onOpen: () => opened++,
                ),
              ),
            ),
          ),
        ),
        theme: activityTheme(Brightness.light, _viewport.width),
        textScale: 3,
      ),
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(
      tester.getSize(find.byType(ActionLeadCard)).height,
      greaterThanOrEqualTo(44),
    );

    await tester.tap(find.byType(ActionLeadCard));
    await tester.pump();
    expect(opened, 1);
  });
}