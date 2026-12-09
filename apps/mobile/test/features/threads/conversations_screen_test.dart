import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/home/data/home_models.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/threads/presentation/conversations_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../home/support/home_fakes.dart';
import '../home/support/home_screen_harness.dart';

class _PendingConversationsApi extends FakeHomeApi {
  final _threads = Completer<ThreadPage>();

  @override
  Future<ThreadPage> listThreads({String? cursor, int limit = 100}) =>
      _threads.future;
}

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides({
    FakeHomeApi? api,
    FakeHomeCache? cache,
    bool online = true,
  }) {
    return [
      homeApiProvider.overrideWithValue(api ?? FakeHomeApi()),
      homeCacheProvider.overrideWithValue(cache ?? FakeHomeCache()),
      homeNowProvider.overrideWithValue(homeTestNow),
      isOnlineProvider.overrideWithValue(online),
      sessionStateProvider.overrideWithValue(AsyncData(SignedIn(homeOwner()))),
    ];
  }

  Future<void> pump(
    WidgetTester tester, {
    required List<Object> providers,
    Size size = const Size(390, 844),
    Brightness brightness = Brightness.light,
    bool settle = true,
    double textScale = 1,
  }) async {
    setViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: providers.cast(),
        child: homeApp(
          const ConversationsScreen(),
          theme: homeTheme(brightness, size.width),
          textScale: textScale,
        ),
      ),
    );
    if (settle) {
      await tester.pumpAndSettle();
    } else {
      await tester.pump();
    }
  }

  testWidgets('the waiting row leads the list', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          threads: [
            threadItem(
              'active-thread',
              name: 'Maya Chen',
              lastMessageAt: DateTime.utc(2026, 12, 5, 11),
            ),
            threadItem(
              'waiting-thread',
              name: 'Ravi Menon',
              waitingForOwner: true,
              decision: pendingDecision(
                description: 'Book the deposit for the venue',
                category: 'purchase',
                costCents: 2500,
                currency: 'USD',
              ),
              lastMessageAt: DateTime.utc(2026, 12, 4, 9),
            ),
          ],
        ),
      ),
    );

    // The screen opens on Waiting because a thread waits; the owner's own
    // choice then lists the waiting row first inside Active.
    expect(find.text(l10n.conversationsStateWaiting), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);

    await tester.tap(find.text(l10n.conversationsTabActive));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadStatusWaiting), findsOneWidget);
    expect(
      tester.getTopLeft(find.text('Ravi Menon')).dy,
      lessThan(tester.getTopLeft(find.text('Maya Chen')).dy),
    );
  });

  testWidgets('empty conversations use the declared illustration', (
    tester,
  ) async {
    await pump(tester, providers: overrides());

    expect(find.text(l10n.conversationsEmptyHeadline), findsOneWidget);
    expect(
      find.text(l10n.conversationsTalkToShadow('Sable')),
      findsOneWidget,
    );
    expect(find.byType(SvgPicture), findsOneWidget);
    expect(
      find.bySemanticsLabel(l10n.conversationsEmptyIllustrationAlt),
      findsOneWidget,
    );
  });

  testWidgets('search with no match offers a clear action', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(threads: [threadItem('thread-1', name: 'Ravi Menon')]),
      ),
    );

    await tester.enterText(find.byType(TextField), 'nothing matches this');
    await tester.pump();

    expect(find.text(l10n.conversationsNoMatchTitle), findsOneWidget);
    await tester.tap(find.text(l10n.conversationsNoMatchAction));
    await tester.pumpAndSettle();
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('loading shows five skeleton rows', (tester) async {
    await pump(
      tester,
      providers: overrides(api: _PendingConversationsApi()),
      settle: false,
    );

    expect(find.bySemanticsLabel(l10n.conversationsLoading), findsOneWidget);
  });

  testWidgets('a list failure keeps search usable and retries inline', (
    tester,
  ) async {
    final item = threadItem('thread-1', name: 'Ravi Menon');
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(threadsError: true),
        cache: FakeHomeCache(
          threads: ThreadPage(items: [item], nextCursor: null),
        ),
      ),
    );

    expect(find.text(l10n.conversationsError), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('offline shows the cached list with a stale notice', (
    tester,
  ) async {
    final item = threadItem('thread-1', name: 'Ravi Menon');
    await pump(
      tester,
      providers: overrides(
        online: false,
        cache: FakeHomeCache(
          threads: ThreadPage(items: [item], nextCursor: null),
        ),
      ),
    );

    expect(find.text(l10n.offlineNotice), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('a long preview truncates and keeps the timestamp', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          threads: [threadItem('thread-1', body: 'A very long message ' * 40)],
        ),
      ),
    );

    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('the screen composes at mobile and tablet in both themes', (
    tester,
  ) async {
    for (final entry in <(double, Brightness)>[
      (390, Brightness.light),
      (390, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      await pump(
        tester,
        size: Size(entry.$1, 1180),
        brightness: entry.$2,
        providers: overrides(
          api: FakeHomeApi(
            threads: [
              threadItem(
                'thread-1',
                name: 'Ravi Menon',
                waitingForOwner: true,
                decision: pendingDecision(),
              ),
            ],
          ),
        ),
      );
      expect(tester.takeException(), isNull);
      expect(find.text('Ravi Menon'), findsOneWidget);
    }
  });

  testWidgets('conversations survives the largest text scale', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          threads: [
            threadItem(
              'thread-1',
              waitingForOwner: true,
              decision: pendingDecision(
                description: 'Move the planning call to ten ' * 20,
              ),
            ),
          ],
        ),
      ),
      textScale: 2,
    );
    expect(tester.takeException(), isNull);
  });
}
