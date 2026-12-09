import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/home/data/home_models.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/threads/presentation/conversations_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../home/support/home_fakes.dart' as home;
import '../home/support/home_screen_harness.dart';

/// Screen 7 names the cause on a paused row above the latest message
/// (C-001 revision 14, FEAT-004).
void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides(List<ThreadListItem> threads) => [
    homeApiProvider.overrideWithValue(home.FakeHomeApi(threads: threads)),
    homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
    homeNowProvider.overrideWithValue(homeTestNow),
    isOnlineProvider.overrideWithValue(true),
    sessionStateProvider.overrideWithValue(AsyncData(SignedIn(homeOwner()))),
  ];

  Future<void> pump(
    WidgetTester tester,
    List<ThreadListItem> threads, {
    double textScale = 1,
    bool openClosed = true,
  }) async {
    setViewport(tester, size: const Size(393, 852));
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(threads).cast(),
        child: homeApp(
          const ConversationsScreen(),
          theme: homeTheme(Brightness.light, 393),
          textScale: textScale,
        ),
      ),
    );
    await tester.pumpAndSettle();
    if (openClosed) {
      // A paused thread is not active, so Screen 7 lists it under Closed.
      await tester.tap(find.text(l10n.conversationsTabClosed));
      await tester.pumpAndSettle();
    }
  }

  testWidgets('a paused row names the owner who set the pause', (tester) async {
    await pump(tester, [
      home.threadItem(
        'paused-by-you',
        name: 'Ravi Menon',
        body: 'First preview.',
        status: 'paused',
        pauseCauses: const ['owner'],
        pausedByUserId: 'user-1',
      ),
      home.threadItem(
        'paused-by-other',
        name: 'Maya Chen',
        status: 'paused',
        pauseCauses: const ['owner'],
        pausedByUserId: 'user-2',
      ),
    ]);

    expect(find.text(l10n.conversationsPausedByYou), findsOneWidget);
    expect(
      find.text(l10n.conversationsPausedByOwner('Maya Chen')),
      findsOneWidget,
    );

    // The label sits above the latest message and its time (Screen 7 Thread
    // row Paused).
    expect(
      tester.getTopLeft(find.text(l10n.conversationsPausedByYou)).dy,
      lessThan(tester.getTopLeft(find.text('First preview.')).dy),
    );
  });

  testWidgets('a paused row names a safety, provider, or mixed cause', (
    tester,
  ) async {
    await pump(tester, [
      home.threadItem(
        'safety',
        name: 'Ada Lovelace',
        status: 'paused',
        pauseCauses: const ['safety'],
      ),
      home.threadItem(
        'provider',
        name: 'Grace Hopper',
        status: 'paused',
        pauseCauses: const ['provider'],
      ),
      home.threadItem(
        'mixed',
        name: 'Tomas Reed',
        status: 'paused',
        pauseCauses: const ['owner', 'safety'],
        pausedByUserId: 'user-1',
      ),
    ]);

    expect(find.text(l10n.conversationsPausedByYou), findsOneWidget);
    expect(find.text(l10n.conversationsPausedSafety), findsNWidgets(2));
    expect(find.text(l10n.conversationsPausedProvider), findsOneWidget);
  });
  testWidgets('a mixed paused row survives the largest text scale', (
    tester,
  ) async {
    await pump(tester, [
      home.threadItem(
        'mixed',
        name: 'Tomas Reed',
        status: 'paused',
        pauseCauses: const ['owner', 'safety'],
        pausedByUserId: 'user-1',
      ),
    ], textScale: 2);

    expect(tester.takeException(), isNull);
    expect(find.text(l10n.conversationsPausedByYou), findsOneWidget);
    expect(find.text(l10n.conversationsPausedSafety), findsOneWidget);
  });
  testWidgets('a paused row that waits still names the wait and the pause', (
    tester,
  ) async {
    await pump(tester, [
      home.threadItem(
        'paused-waiting',
        name: 'Ravi Menon',
        status: 'paused',
        pauseCauses: const ['owner'],
        pausedByUserId: 'user-1',
        waitingForOwner: true,
        decision: home.pendingDecision(),
      ),
    ], openClosed: false);

    expect(find.text(l10n.threadStatusWaiting), findsOneWidget);
    expect(find.text(l10n.conversationsPausedByYou), findsOneWidget);
  });
}
