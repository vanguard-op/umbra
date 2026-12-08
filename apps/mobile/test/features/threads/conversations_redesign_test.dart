import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/home/data/home_models.dart';
import 'package:umbra/features/threads/presentation/conversations_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../home/support/home_fakes.dart' as home;
import '../home/support/home_screen_harness.dart';

/// Screen 7's compact filter and row focus (FEAT-004, FEAT-007).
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
    Size size = const Size(393, 852),
  }) async {
    setViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(threads).cast(),
        child: homeApp(
          const ConversationsScreen(),
          theme: homeTheme(Brightness.light, size.width),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  List<ThreadListItem> mixedThreads() => [
    home.threadItem(
      'waiting-1',
      name: 'Ravi Menon',
      waitingForOwner: true,
      decision: home.pendingDecision(
        description: 'Confirm the deposit',
        category: 'purchase',
        costCents: 2500,
        currency: 'USD',
      ),
      lastMessageAt: DateTime.utc(2026, 12, 5, 10),
    ),
    home.threadItem(
      'waiting-2',
      name: 'Maya Chen',
      waitingForOwner: true,
      decision: home.pendingDecision(description: 'Move the planning call'),
      lastMessageAt: DateTime.utc(2026, 12, 5, 9),
    ),
    home.threadItem(
      'active-1',
      name: 'Tomas Reed',
      lastMessageAt: DateTime.utc(2026, 12, 5, 8),
    ),
    home.threadItem(
      'paused-1',
      name: 'Ada Lovelace',
      status: 'paused',
      lastMessageAt: DateTime.utc(2026, 12, 4, 8),
    ),
    home.threadItem(
      'closed-1',
      name: 'Grace Hopper',
      status: 'closed',
      lastMessageAt: DateTime.utc(2026, 12, 3, 8),
    ),
  ];

  testWidgets('the compact filter is one row with counts and state meaning', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    await pump(tester, mixedThreads());

    // Active includes the two waiting exchanges; closed carries paused and
    // closed rows, so no thread disappears from every view.
    expect(
      find.bySemanticsLabel(l10n.conversationsFilterSemantics('Active', 3)),
      findsOneWidget,
    );
    expect(
      find.bySemanticsLabel(l10n.conversationsFilterSemantics('Waiting', 2)),
      findsOneWidget,
    );
    expect(
      find.bySemanticsLabel(l10n.conversationsFilterSemantics('Closed', 2)),
      findsOneWidget,
    );

    final labels = [
      l10n.conversationsTabActive,
      l10n.conversationsTabWaiting,
      l10n.conversationsTabClosed,
    ];
    final tops = [
      for (final label in labels) tester.getTopLeft(find.text(label)).dy,
    ];
    expect(tops.toSet(), hasLength(1));
    for (final label in labels) {
      final rect = tester.getRect(find.text(label));
      expect(rect.left, greaterThanOrEqualTo(0));
      expect(rect.right, lessThanOrEqualTo(393));
    }

    // Something waits, so the screen opens on Waiting; the selected state
    // explains itself in one supporting line.
    expect(find.text(l10n.conversationsStateWaiting), findsOneWidget);

    await tester.tap(find.text(l10n.conversationsTabActive));
    await tester.pumpAndSettle();
    expect(find.text(l10n.conversationsStateActive), findsOneWidget);

    await tester.tap(find.text(l10n.conversationsTabClosed));
    await tester.pumpAndSettle();
    expect(find.text(l10n.conversationsStateClosed), findsOneWidget);
    expect(find.text('Ada Lovelace'), findsOneWidget);
    expect(find.text('Grace Hopper'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsNothing);
    semantics.dispose();
  });

  testWidgets('a screen that opens with a waiting thread opens on Waiting', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    await pump(tester, [
      home.threadItem(
        'paused-waiting',
        name: 'Ravi Menon',
        status: 'paused',
        waitingForOwner: true,
        decision: home.pendingDecision(),
      ),
      home.threadItem('quiet', name: 'Maya Chen'),
    ]);

    expect(
      find.bySemanticsLabel(l10n.conversationsFilterSemantics('Active', 1)),
      findsOneWidget,
    );
    expect(
      find.bySemanticsLabel(l10n.conversationsFilterSemantics('Waiting', 1)),
      findsOneWidget,
    );

    // The waiting row is visible without the owner touching the filter.
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text(l10n.conversationsStateWaiting), findsOneWidget);

    // The owner's own choice wins from then on.
    await tester.tap(find.text(l10n.conversationsTabActive));
    await tester.pumpAndSettle();
    expect(find.text('Ravi Menon'), findsNothing);
    expect(find.text('Maya Chen'), findsOneWidget);
    semantics.dispose();
  });

  testWidgets('conversations offers exactly one search affordance', (
    tester,
  ) async {
    await pump(tester, mixedThreads());

    expect(find.byType(TextField), findsOneWidget);
    expect(find.byIcon(Icons.search), findsNothing);
    expect(find.byTooltip(l10n.conversationsSearchLabel), findsNothing);
  });

  testWidgets('a waiting row carries its next action, not an empty message', (
    tester,
  ) async {
    await pump(tester, [
      home.threadItem(
        'waiting-1',
        name: 'Ravi Menon',
        body: null,
        waitingForOwner: true,
        decision: home.pendingDecision(description: 'Pick a time for dinner'),
      ),
    ]);

    expect(find.text(l10n.threadStatusWaiting), findsWidgets);
    expect(find.text(l10n.threadWaitingNoMessage), findsOneWidget);
    expect(find.text(l10n.threadNoMessage), findsNothing);
  });

  testWidgets('an owner-shadow row names the shadow instead of a friend', (
    tester,
  ) async {
    final label = "Sable · agent for Dana Whitfield";
    final item = home
        .threadItem(
          'owner-shadow',
          kind: 'owner_shadow',
          withCounterpart: false,
        )
        .copyWith(
          lastMessage: ThreadLastMessage(
            message: home
                .threadMessage('owner-shadow')
                .copyWith(disclosureLabel: label),
          ),
        );

    await pump(tester, [item]);

    expect(find.text('Sable'), findsOneWidget);
    expect(find.text(l10n.threadFallbackName), findsNothing);
  });

  testWidgets('the filter stays one row at the largest text scale', (
    tester,
  ) async {
    setViewport(tester, size: const Size(393, 852));
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(mixedThreads()).cast(),
        child: homeApp(
          const ConversationsScreen(),
          theme: homeTheme(Brightness.light, 393),
          textScale: 2,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text(l10n.conversationsTabWaiting), findsOneWidget);
  });
}
