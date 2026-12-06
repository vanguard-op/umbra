import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/thread_fakes.dart';
import 'support/thread_screen_harness.dart';

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides({
    FakeThreadApi? api,
    FakeThreadCache? cache,
    bool online = true,
  }) {
    return [
      threadApiProvider.overrideWithValue(api ?? FakeThreadApi()),
      threadCacheProvider.overrideWithValue(cache ?? FakeThreadCache()),
      threadNowProvider.overrideWithValue(threadTestNow),
      isOnlineProvider.overrideWithValue(online),
      sessionStateProvider.overrideWithValue(
        AsyncData(SignedIn(threadOwner())),
      ),
      outboxStoreProvider.overrideWithValue(MemoryOutboxStore()),
    ];
  }

  Future<void> pump(
    WidgetTester tester, {
    required List<Object> providers,
    Size size = const Size(390, 1100),
    Brightness brightness = Brightness.light,
  }) async {
    setThreadViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: providers.cast(),
        child: threadApp(
          const ThreadScreen(threadId: 'thread-1'),
          theme: threadTheme(brightness, size.width),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets('a filed report shows its status, category, filed time, and a '
      'Settings link after the dialog closes', (tester) async {
    final api = FakeThreadApi(messages: [], reports: []);
    await pump(tester, providers: overrides(api: api));

    await tester.tap(find.byTooltip(l10n.threadOptions));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.threadReport));
    await tester.pumpAndSettle();

    await tester.tap(find.byType(DropdownButtonFormField<String>));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.threadReportHarassment).last);
    await tester.pumpAndSettle();

    await tester.enterText(
      find.descendant(
        of: find.byType(AlertDialog),
        matching: find.byType(TextField),
      ),
      'The shadow kept insulting me.',
    );
    await tester.tap(find.text(l10n.threadReportSubmit));
    await tester.pumpAndSettle();
    expect(find.text(l10n.threadReportReceived), findsOneWidget);

    await tester.tap(find.text(l10n.threadReportClose));
    await tester.pumpAndSettle();

    expect(api.reportCalls, 1);
    expect(find.text(l10n.threadReportStatusOpenTitle), findsOneWidget);
    expect(find.text(l10n.threadReportStatusOpenBody), findsOneWidget);
    expect(find.text(l10n.threadReportHarassment), findsOneWidget);
    expect(find.text(l10n.threadReportStatusSettingsLink), findsOneWidget);
  });

  testWidgets('every report outcome renders its own copy', (tester) async {
    final cases = <(String, DateTime?)>[
      ('open', null),
      ('triaged', null),
      ('resolved', threadTestNow),
      ('dismissed', threadTestNow),
    ];
    for (final entry in cases) {
      await pump(
        tester,
        providers: overrides(
          api: FakeThreadApi(
            reports: [threadReport(status: entry.$1, resolvedAt: entry.$2)],
          ),
        ),
      );

      final title = switch (entry.$1) {
        'triaged' => l10n.threadReportStatusTriagedTitle,
        'resolved' => l10n.threadReportStatusResolvedTitle,
        'dismissed' => l10n.threadReportStatusDismissedTitle,
        _ => l10n.threadReportStatusOpenTitle,
      };
      final body = switch (entry.$1) {
        'triaged' => l10n.threadReportStatusTriagedBody,
        'resolved' => l10n.threadReportStatusResolvedBody,
        'dismissed' => l10n.threadReportStatusDismissedBody,
        _ => l10n.threadReportStatusOpenBody,
      };
      expect(find.text(title), findsOneWidget);
      expect(find.text(body), findsOneWidget);
      if (entry.$2 != null) {
        expect(find.text(l10n.threadReportStatusResolvedOn), findsOneWidget);
      } else {
        expect(find.text(l10n.threadReportStatusResolvedOn), findsNothing);
      }
    }
  });

  testWidgets('a failed report status read retries without losing the thread', (
    tester,
  ) async {
    final api = FakeThreadApi(
      messages: [threadItem()],
      reportsError: const NetworkFailure(),
    );
    await pump(tester, providers: overrides(api: api));

    expect(find.text(l10n.threadReportStatusErrorTitle), findsOneWidget);
    expect(find.text('Saturday at ten works for both of us.'), findsOneWidget);

    api.reportsError = null;
    api.reports = [threadReport()];
    await tester.tap(find.text(l10n.threadReportStatusRetry));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadReportStatusErrorTitle), findsNothing);
    expect(find.text(l10n.threadReportStatusOpenTitle), findsOneWidget);
  });

  testWidgets('blocking closes the thread and shows the blocked notice', (
    tester,
  ) async {
    final api = FakeThreadApi(messages: [threadItem()]);
    await pump(tester, providers: overrides(api: api));

    await tester.tap(find.byTooltip(l10n.threadOptions));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.threadBlockMenu('Ravi Menon')));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadBlockTitle('Ravi Menon')), findsOneWidget);
    await tester.tap(find.text(l10n.threadBlockConfirm));
    await tester.pumpAndSettle();

    expect(api.blockCalls, 1);
    expect(api.lastBlockedUserId, 'user-2');
    expect(find.text(l10n.threadBlockedTitle('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.threadBlockedBody), findsOneWidget);
    expect(find.text(l10n.threadComposerReadOnly), findsOneWidget);
    expect(find.text(l10n.threadApprovalTitle), findsNothing);
  });

  testWidgets('a failed block keeps the dialog open and the thread unchanged', (
    tester,
  ) async {
    final api = FakeThreadApi(
      messages: [threadItem()],
      blocksError: const ServerFailure(),
    );
    await pump(tester, providers: overrides(api: api));

    await tester.tap(find.byTooltip(l10n.threadOptions));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.threadBlockMenu('Ravi Menon')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.threadBlockConfirm));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadBlockTitle('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.threadBlockError), findsOneWidget);
    expect(find.text(l10n.threadComposerReadOnly), findsNothing);
  });

  testWidgets('unblocking restores consent none and announces it', (
    tester,
  ) async {
    final api = FakeThreadApi(
      messages: [threadItem()],
      blocks: [threadBlock()],
    );
    await pump(tester, providers: overrides(api: api));

    expect(find.text(l10n.threadBlockedTitle('Ravi Menon')), findsOneWidget);
    await tester.tap(find.widgetWithText(UmbraButton, l10n.threadUnblock));
    await tester.pumpAndSettle();

    expect(api.unblockCalls, 1);
    expect(api.lastDeletedBlockId, 'block-1');
    expect(find.text(l10n.threadUnblocked('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.threadBlockedTitle('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadConsentEndedTitle), findsOneWidget);
    expect(find.text(l10n.threadComposerReadOnly), findsOneWidget);
  });

  testWidgets('a block placed on the viewer reads as unavailable with no '
      'block label or block control', (tester) async {
    final api = FakeThreadApi(
      messages: [threadItem()],
      friendships: threadFriendshipPage(status: 'blocked'),
    );
    await pump(tester, providers: overrides(api: api));

    expect(find.text(l10n.threadUnavailableTitle), findsOneWidget);
    expect(find.text(l10n.threadUnavailableBody), findsOneWidget);
    expect(find.text(l10n.threadBlockedTitle('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadComposerReadOnly), findsOneWidget);

    await tester.tap(find.byTooltip(l10n.threadOptions));
    await tester.pumpAndSettle();
    expect(find.text(l10n.threadBlockMenu('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadUnblockMenu('Ravi Menon')), findsNothing);
  });

  testWidgets('blocked and report states compose at mobile and tablet in both '
      'themes', (tester) async {
    for (final entry in <(double, Brightness)>[
      (390, Brightness.light),
      (390, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      await pump(
        tester,
        size: Size(entry.$1, 1200),
        brightness: entry.$2,
        providers: overrides(
          api: FakeThreadApi(
            messages: [threadItem()],
            blocks: [threadBlock()],
            reports: [threadReport(status: 'triaged')],
          ),
        ),
      );
      expect(tester.takeException(), isNull);
      expect(find.text(l10n.threadBlockedTitle('Ravi Menon')), findsOneWidget);
      expect(find.text(l10n.threadReportStatusTriagedTitle), findsOneWidget);
    }
  });
}
