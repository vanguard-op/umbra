import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/threads/data/thread_models.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/thread_fakes.dart';
import 'support/thread_screen_harness.dart';

/// Screen 8 pause and resume: the menu follows the pause causes, the notice
/// names the owner who paused, only that owner can resume, and a rejected
/// write leaves the thread as it was (FEAT-004, C-001 revision 14).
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
    WidgetTester tester,
    FakeThreadApi api, {
    Size size = const Size(390, 844),
    Brightness brightness = Brightness.light,
    double textScale = 1,
  }) async {
    setThreadViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(api).cast(),
        child: threadApp(
          const ThreadScreen(threadId: 'thread-1'),
          theme: threadTheme(brightness, size.width),
          textScale: textScale,
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  Future<void> openMenu(WidgetTester tester) async {
    await tester.tap(find.byIcon(Icons.more_vert));
    await tester.pumpAndSettle();
  }

  ThreadDetailEntity ownerPause({
    String pausedByUserId = 'user-1',
    List<String> pauseCauses = const ['owner'],
  }) => threadDetail(
    thread: threadEntity(
      status: 'paused',
      pauseCauses: pauseCauses,
      pausedByUserId: pausedByUserId,
      pausedAt: threadTestCreatedAt,
    ),
  );

  testWidgets('pausing names the owner and offers resume only to them', (
    tester,
  ) async {
    final api = FakeThreadApi(messages: [threadItem()]);
    await pump(tester, api);

    await openMenu(tester);
    expect(find.text(l10n.threadPause), findsOneWidget);
    expect(find.text(l10n.threadResume), findsNothing);

    await tester.tap(find.text(l10n.threadPause));
    await tester.pumpAndSettle();

    expect(api.updateCalls, 1);
    expect(api.lastUpdateStatus, 'paused');
    expect(find.text(l10n.threadPausedByYouTitle), findsOneWidget);
    expect(find.text(l10n.threadPausedWhen(l10n.timeJustNow)), findsOneWidget);

    await openMenu(tester);
    expect(find.text(l10n.threadResume), findsOneWidget);
    expect(find.text(l10n.threadPause), findsNothing);
  });

  testWidgets('the other owner sees the pauser, can still write, and cannot '
      'resume', (tester) async {
    final api = FakeThreadApi(
      detail: ownerPause(pausedByUserId: 'user-2'),
      messages: [threadItem()],
    );
    await pump(tester, api);

    expect(
      find.text(l10n.threadPausedByOwnerTitle('Ravi Menon')),
      findsOneWidget,
    );
    expect(
      find.text(l10n.threadPausedWhen(l10n.timeHoursAgo(2))),
      findsOneWidget,
    );

    await tester.enterText(find.byType(TextField), 'Still on for ten?');
    await tester.pump();
    await tester.tap(find.byTooltip(l10n.threadComposerSend));
    await tester.pumpAndSettle();
    expect(api.sendCalls, 1);

    await openMenu(tester);
    expect(find.text(l10n.threadResume), findsNothing);
    expect(find.text(l10n.threadPause), findsNothing);
  });

  testWidgets('resuming clears the owner pause and re-offers pause', (
    tester,
  ) async {
    final api = FakeThreadApi(detail: ownerPause());
    await pump(tester, api);

    await openMenu(tester);
    await tester.tap(find.text(l10n.threadResume));
    await tester.pumpAndSettle();

    expect(api.updateCalls, 1);
    expect(api.lastUpdateStatus, 'active');
    expect(find.text(l10n.threadPausedByYouTitle), findsNothing);

    await openMenu(tester);
    expect(find.text(l10n.threadPause), findsOneWidget);
    expect(find.text(l10n.threadResume), findsNothing);
  });

  testWidgets('an owner pause and a safety review show both notices and no '
      'resume', (tester) async {
    final api = FakeThreadApi(
      detail: ownerPause(pauseCauses: const ['owner', 'safety']),
    );
    await pump(tester, api);

    expect(find.text(l10n.threadPausedByYouTitle), findsOneWidget);
    expect(find.text(l10n.threadPausedTitle), findsOneWidget);
    expect(find.text(l10n.threadPausedSafety), findsOneWidget);

    await openMenu(tester);
    expect(find.text(l10n.threadResume), findsNothing);
    expect(find.text(l10n.threadPause), findsNothing);
  });

  testWidgets('a provider pause explains itself and offers no resume', (
    tester,
  ) async {
    final api = FakeThreadApi(
      detail: ownerPause(pauseCauses: const ['provider']),
    );
    await pump(tester, api);

    expect(find.text(l10n.threadPausedProvider), findsOneWidget);

    await openMenu(tester);
    expect(find.text(l10n.threadResume), findsNothing);
    expect(find.text(l10n.threadPause), findsNothing);
  });

  testWidgets('forbidden threads expose no pause control', (tester) async {
    // Owner-shadow conversations have no thread menu at all.
    await pump(
      tester,
      FakeThreadApi(detail: threadDetail(kind: 'owner_shadow')),
    );
    expect(find.byIcon(Icons.more_vert), findsNothing);
    expect(find.text(l10n.threadPause), findsNothing);

    // Closed, blocked, consent-ended, and unavailable threads keep the menu
    // but drop the pause and resume items.
    final forbidden = <FakeThreadApi>[
      FakeThreadApi(detail: threadDetail(status: 'closed')),
      FakeThreadApi(blocks: [threadBlock()]),
      FakeThreadApi(friendships: threadFriendshipPage(shadowConsent: 'none')),
      FakeThreadApi(friendships: threadFriendshipPage(status: 'blocked')),
    ];
    for (final api in forbidden) {
      await pump(tester, api);
      await openMenu(tester);
      // The menu opened; only the pause control is absent.
      expect(find.text(l10n.threadReport), findsOneWidget);
      expect(find.text(l10n.threadPause), findsNothing);
      expect(find.text(l10n.threadResume), findsNothing);
      // Close the popup before the next case replaces the tree, so the next
      // tap opens a menu instead of dismissing this one.
      await tester.tapAt(const Offset(8, 300));
      await tester.pumpAndSettle();
    }
  });

  testWidgets('a failed pause leaves the thread active with an inline error', (
    tester,
  ) async {
    final api = FakeThreadApi(
      messages: [threadItem()],
      pauseError: const ServerFailure(),
    );
    await pump(tester, api);

    await openMenu(tester);
    await tester.tap(find.text(l10n.threadPause));
    await tester.pumpAndSettle();

    expect(api.updateCalls, 1);
    expect(find.text(l10n.threadActionGeneric), findsOneWidget);
    expect(find.text(l10n.threadPausedByYouTitle), findsNothing);

    await openMenu(tester);
    expect(find.text(l10n.threadPause), findsOneWidget);
    expect(find.text(l10n.threadResume), findsNothing);
  });

  testWidgets('a failed resume leaves the thread paused with resume offered', (
    tester,
  ) async {
    final api = FakeThreadApi(
      detail: ownerPause(),
      pauseError: const ServerFailure(),
    );
    await pump(tester, api);

    await openMenu(tester);
    await tester.tap(find.text(l10n.threadResume));
    await tester.pumpAndSettle();

    expect(api.updateCalls, 1);
    expect(find.text(l10n.threadActionGeneric), findsOneWidget);
    expect(find.text(l10n.threadPausedByYouTitle), findsOneWidget);

    await openMenu(tester);
    expect(find.text(l10n.threadResume), findsOneWidget);
    expect(find.text(l10n.threadPause), findsNothing);
  });
  testWidgets('every pause cause composes at mobile and tablet in both '
      'themes', (tester) async {
    for (final entry in <(double, Brightness)>[
      (390, Brightness.light),
      (390, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      await pump(
        tester,
        FakeThreadApi(
          detail: ownerPause(
            pauseCauses: const ['owner', 'safety', 'provider'],
          ),
          messages: [threadItem()],
        ),
        size: Size(entry.$1, 1180),
        brightness: entry.$2,
      );
      expect(tester.takeException(), isNull);
      expect(find.text(l10n.threadPausedByYouTitle), findsOneWidget);
      expect(find.text(l10n.threadPausedProvider), findsOneWidget);
    }
  });

  testWidgets('the pause notice survives the largest text scale', (
    tester,
  ) async {
    await pump(
      tester,
      FakeThreadApi(
        detail: ownerPause(pauseCauses: const ['owner', 'safety', 'provider']),
      ),
      textScale: 2,
    );
    expect(tester.takeException(), isNull);
    // The timeline opens at the latest reply; scroll back to the first pause
    // notice to read the pauser at the largest text scale.
    await tester.drag(find.byType(ListView), const Offset(0, 1200));
    await tester.pumpAndSettle();
    expect(find.text(l10n.threadPausedByYouTitle), findsOneWidget);
  });
}
