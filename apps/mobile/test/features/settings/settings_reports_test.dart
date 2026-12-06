import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import 'support/screen_harness.dart';
import 'support/settings_fakes.dart';

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  testWidgets('reports load behind skeleton rows', (tester) async {
    await pumpSettingsScreen(tester, settle: false);

    expect(find.text(l10n.settingsReportsHeading), findsOneWidget);
    expect(find.bySemanticsLabel(l10n.settingsReportsLoading), findsOneWidget);
    await tester.pumpAndSettle();
  });

  testWidgets('empty reports point back to a conversation', (tester) async {
    await pumpSettingsScreen(tester, api: FakeSettingsApi());

    expect(find.text(l10n.settingsReportsEmpty), findsOneWidget);
  });

  testWidgets('a filed report lists its thread, category, filed time, and '
      'status', (tester) async {
    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(
        reports: [settingsReport(category: 'harassment')],
        threadNames: [settingsThreadName()],
      ),
    );

    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text(l10n.settingsReportsStatusOpen), findsOneWidget);
    expect(find.text(l10n.settingsReportsOutcomeOpen), findsOneWidget);
    expect(find.text(l10n.threadReportHarassment), findsOneWidget);
    expect(find.text(l10n.settingsReportsFiledLabel), findsOneWidget);
    expect(find.text(l10n.settingsReportsResolvedLabel), findsNothing);
  });

  testWidgets('each resolved or dismissed report adds its outcome and '
      'resolution date', (tester) async {
    for (final status in ['triaged', 'resolved', 'dismissed']) {
      await pumpSettingsScreen(
        tester,
        api: FakeSettingsApi(
          reports: [
            settingsReport(
              status: status,
              resolvedAt: status == 'triaged' ? null : settingsTestNow,
            ),
          ],
          threadNames: [settingsThreadName()],
        ),
      );

      final label = switch (status) {
        'triaged' => l10n.settingsReportsStatusTriaged,
        'resolved' => l10n.settingsReportsStatusResolved,
        _ => l10n.settingsReportsStatusDismissed,
      };
      final outcome = switch (status) {
        'triaged' => l10n.settingsReportsOutcomeTriaged,
        'resolved' => l10n.settingsReportsOutcomeResolved,
        _ => l10n.settingsReportsOutcomeDismissed,
      };
      expect(find.text(label), findsWidgets);
      expect(find.text(outcome), findsOneWidget);
      if (status == 'triaged') {
        expect(find.text(l10n.settingsReportsResolvedLabel), findsNothing);
      } else {
        expect(find.text(l10n.settingsReportsResolvedLabel), findsWidgets);
      }
    }
  });

  testWidgets('a failed reports read stays inline with a retry', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(800, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final api = FakeSettingsApi(reportsReadFailure: const NetworkFailure());
    await pumpSettingsScreen(tester, api: api);

    expect(find.text(l10n.settingsReportsErrorTitle), findsOneWidget);
    expect(find.text('Your profile'), findsOneWidget);

    api.reportsReadFailure = null;
    api.reports = [settingsReport()];
    api.threadNames = [settingsThreadName()];
    await tester.scrollUntilVisible(
      find.widgetWithText(UmbraButton, l10n.settingsReportsRetry),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(
      find.widgetWithText(UmbraButton, l10n.settingsReportsRetry),
    );
    await tester.pumpAndSettle();

    expect(find.text(l10n.settingsReportsErrorTitle), findsNothing);
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('offline shows the cached reports behind a stale notice', (
    tester,
  ) async {
    final cache = FakeSettingsCache(
      profile: settingsUser(),
      reports: [settingsReport()],
      threadNames: [settingsThreadName()],
    );
    await pumpSettingsScreen(
      tester,
      api: FakeSettingsApi(),
      cache: cache,
      online: false,
    );

    expect(find.text(l10n.settingsReportsOfflineBody), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text(l10n.settingsReportsStatusOpen), findsOneWidget);
  });

  testWidgets('the reports section composes at mobile and tablet in both '
      'themes', (tester) async {
    for (final entry in <(Size, UmbraDeviceClass, bool)>[
      (const Size(390, 844), UmbraDeviceClass.mobile, false),
      (const Size(390, 844), UmbraDeviceClass.mobile, true),
      (const Size(1024, 768), UmbraDeviceClass.tablet, false),
      (const Size(1024, 768), UmbraDeviceClass.tablet, true),
    ]) {
      tester.view.physicalSize = entry.$1;
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      await pumpSettingsScreen(
        tester,
        deviceClass: entry.$2,
        dark: entry.$3,
        api: FakeSettingsApi(
          reports: [
            settingsReport(),
            settingsReport(
              id: 'report-2',
              status: 'resolved',
              resolvedAt: settingsTestNow,
            ),
          ],
          threadNames: [settingsThreadName()],
        ),
      );

      expect(tester.takeException(), isNull);
      expect(find.text(l10n.settingsReportsHeading), findsOneWidget);
    }
  });
}
