import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/activity/data/activity_models.dart';

import 'support/activity_fakes.dart';
import 'support/activity_harness.dart';

/// Screen 15 Date range filter (FEAT-008): the preset windows, the custom
/// range, the query round trip, and the inclusive createdAt match.
void main() {
  final now = activityTestNow.toLocal();
  final startOfToday = DateTime(now.year, now.month, now.day);
  final endOfToday = DateTime(
    now.year,
    now.month,
    now.day + 1,
  ).subtract(const Duration(microseconds: 1));

  group('presets', () {
    test('All time carries no bounds and no query', () {
      const range = ActionDateRange.allTime();

      expect(range.isActive, isFalse);
      expect(range.from, isNull);
      expect(range.to, isNull);
      expect(range.toQuery(), isEmpty);
      expect(
        ActionDateRange.fromQuery(const {}, now: now),
        const ActionDateRange.allTime(),
      );
    });

    test('Today spans the local day around now', () {
      final range = ActionDateRange.today(now);

      expect(range.preset, ActionDatePreset.today);
      expect(range.start, startOfToday);
      expect(range.end, endOfToday);
      expect(range.toQuery(), {'range': 'today'});
      expect(ActionDateRange.fromQuery({'range': 'today'}, now: now), range);
    });

    test('Last 7 days counts today and the six days before it', () {
      final range = ActionDateRange.last7Days(now);

      expect(range.preset, ActionDatePreset.last7Days);
      expect(range.start, DateTime(now.year, now.month, now.day - 6));
      expect(range.end, endOfToday);
      expect(range.toQuery(), {'range': '7d'});
      expect(ActionDateRange.fromQuery({'range': '7d'}, now: now), range);
    });

    test('Last 30 days counts today and the twenty-nine days before it', () {
      final range = ActionDateRange.last30Days(now);

      expect(range.preset, ActionDatePreset.last30Days);
      expect(range.start, DateTime(now.year, now.month, now.day - 29));
      expect(range.end, endOfToday);
      expect(range.toQuery(), {'range': '30d'});
      expect(ActionDateRange.fromQuery({'range': '30d'}, now: now), range);
    });
  });

  group('custom range', () {
    test('normalizes both picked dates to whole local days', () {
      final range = ActionDateRange.custom(
        DateTime(2026, 11, 20, 15, 42),
        DateTime(2026, 11, 22, 8, 5),
      );

      expect(range.preset, ActionDatePreset.custom);
      expect(range.start, DateTime(2026, 11, 20));
      expect(
        range.end,
        DateTime(2026, 11, 23).subtract(const Duration(microseconds: 1)),
      );
    });

    test('swaps a reversed pair instead of discarding it', () {
      final range = ActionDateRange.custom(
        DateTime(2026, 11, 22),
        DateTime(2026, 11, 20),
      );

      expect(range.start, DateTime(2026, 11, 20));
      expect(range.end!.day, 22);
    });

    test('round-trips through the location query', () {
      final range = ActionDateRange.custom(
        DateTime(2026, 11, 20),
        DateTime(2026, 11, 22),
      );

      expect(range.toQuery(), {
        'range': 'custom',
        'start': '2026-11-20',
        'end': '2026-11-22',
      });
      expect(ActionDateRange.fromQuery(range.toQuery(), now: now), range);
    });

    test('an unusable custom link falls back to All time', () {
      expect(
        ActionDateRange.fromQuery({'range': 'custom'}, now: now).isActive,
        isFalse,
      );
      expect(
        ActionDateRange.fromQuery({
          'range': 'custom',
          'start': 'not-a-date',
          'end': '2026-11-22',
        }, now: now).isActive,
        isFalse,
      );
      expect(
        ActionDateRange.fromQuery({'range': 'someday'}, now: now).isActive,
        isFalse,
      );
    });
  });

  group('matching', () {
    test(
      'includes both ends of the window and excludes what falls outside',
      () {
        final range = ActionDateRange.custom(
          DateTime(2026, 11, 20),
          DateTime(2026, 11, 22),
        );

        expect(
          range.matches(activityAction('start', createdAt: range.start)),
          isTrue,
        );
        expect(
          range.matches(activityAction('end', createdAt: range.end)),
          isTrue,
        );
        expect(
          range.matches(
            activityAction(
              'before',
              createdAt: range.start!.subtract(const Duration(microseconds: 1)),
            ),
          ),
          isFalse,
        );
        expect(
          range.matches(
            activityAction(
              'after',
              createdAt: range.end!.add(const Duration(microseconds: 1)),
            ),
          ),
          isFalse,
        );
      },
    );

    test('composes with the status and category filters', () {
      final range = ActionDateRange.custom(
        DateTime(2026, 11, 20),
        DateTime(2026, 11, 22),
      );
      final inside = activityAction(
        'inside',
        status: 'executed',
        category: 'scheduling',
        createdAt: DateTime(2026, 11, 21, 9),
      );
      final wrongStatus = activityAction(
        'wrong-status',
        status: 'failed',
        category: 'scheduling',
        createdAt: DateTime(2026, 11, 21, 9),
      );
      final wrongCategory = activityAction(
        'wrong-category',
        status: 'executed',
        category: 'purchase',
        createdAt: DateTime(2026, 11, 21, 9),
      );
      final outside = activityAction(
        'outside',
        status: 'executed',
        category: 'scheduling',
        createdAt: DateTime(2026, 11, 25, 9),
      );

      final filtered = filterActions(
        [inside, wrongStatus, wrongCategory, outside],
        status: ActionStatusFilter.executed,
        category: ActionCategoryFilter.scheduling,
        dateRange: range,
      );

      expect([for (final action in filtered) action.action.id], ['inside']);
    });
  });
}
