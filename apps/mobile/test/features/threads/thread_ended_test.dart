import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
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

  List<Object> overrides(FakeThreadApi api) => [
    threadApiProvider.overrideWithValue(api),
    threadCacheProvider.overrideWithValue(FakeThreadCache()),
    threadNowProvider.overrideWithValue(threadTestNow),
    isOnlineProvider.overrideWithValue(true),
    sessionStateProvider.overrideWithValue(AsyncData(SignedIn(threadOwner()))),
    outboxStoreProvider.overrideWithValue(MemoryOutboxStore()),
  ];

  Future<void> pump(
    WidgetTester tester, {
    required FakeThreadApi api,
    Size size = const Size(390, 1100),
    Brightness brightness = Brightness.light,
  }) async {
    setThreadViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(api).cast(),
        child: threadApp(
          const ThreadScreen(threadId: 'thread-1'),
          theme: threadTheme(brightness, size.width),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets('a revoked friendship reads as ended with no contact control '
      'and Report remaining', (tester) async {
    final api = FakeThreadApi(
      messages: [threadItem()],
      friendships: threadFriendshipPage(status: 'revoked'),
      approval: threadApproval(),
    );
    await pump(tester, api: api);

    expect(find.text(l10n.threadFriendshipEndedTitle), findsOneWidget);
    expect(find.text(l10n.threadFriendshipEndedBody), findsOneWidget);
    expect(find.text(l10n.threadComposerReadOnly), findsOneWidget);
    expect(find.text(l10n.threadApprovalTitle), findsNothing);

    await tester.tap(find.byTooltip(l10n.threadOptions));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadReport), findsOneWidget);
    expect(find.text(l10n.threadPause), findsNothing);
    expect(find.text(l10n.threadResume), findsNothing);
    expect(find.text(l10n.threadWithdraw), findsNothing);
    expect(find.text(l10n.threadTakeOver), findsNothing);
    expect(find.text(l10n.threadBlockMenu('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadUnblockMenu('Ravi Menon')), findsNothing);
  });

  testWidgets('Report still opens from an ended thread', (tester) async {
    final api = FakeThreadApi(
      messages: [threadItem()],
      friendships: threadFriendshipPage(status: 'revoked'),
    );
    await pump(tester, api: api);

    await tester.tap(find.byTooltip(l10n.threadOptions));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.threadReport));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadReportTitle), findsOneWidget);
  });

  testWidgets('an ended thread composes at tablet width in the dark theme', (
    tester,
  ) async {
    final api = FakeThreadApi(
      messages: [threadItem()],
      friendships: threadFriendshipPage(status: 'revoked'),
    );
    await pump(
      tester,
      api: api,
      size: const Size(834, 1112),
      brightness: Brightness.dark,
    );

    expect(tester.takeException(), isNull);
    expect(find.text(l10n.threadFriendshipEndedTitle), findsOneWidget);
  });
}
