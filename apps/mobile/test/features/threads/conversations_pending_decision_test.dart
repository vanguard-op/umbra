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

/// Screen 7 leads a waiting row with the decision it waits on (C-001 revision
/// 13, FEAT-007, Screen 7 Waiting / Lapsed / Long text).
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
  }

  testWidgets('a purchase waiting row leads with the decision and its cost', (
    tester,
  ) async {
    await pump(tester, [
      home.threadItem(
        'waiting',
        name: 'Ravi Menon',
        waitingForOwner: true,
        decision: home.pendingDecision(
          description: 'Book the deposit for the venue',
          category: 'purchase',
          costCents: 2500,
          currency: 'USD',
          expiresAt: DateTime.utc(2026, 12, 5, 18),
        ),
        lastMessageAt: DateTime.utc(2026, 12, 5, 10),
      ),
    ]);

    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text(l10n.threadStatusWaiting), findsOneWidget);
    expect(find.text('Book the deposit for the venue'), findsOneWidget);
    expect(find.text(l10n.threadActionPurchase), findsOneWidget);
    expect(find.text('USD25.00'), findsOneWidget);
    expect(
      find.text(l10n.conversationsDecisionExpires(l10n.timeInHours(6))),
      findsOneWidget,
    );
    expect(find.text('Saturday at ten works for both of us.'), findsOneWidget);

    // The action is the primary line: it sits above the category and cost and
    // above the latest message preview (Screen 7 Waiting).
    expect(
      tester.getTopLeft(find.text('Book the deposit for the venue')).dy,
      lessThan(tester.getTopLeft(find.text(l10n.threadActionPurchase)).dy),
    );
    expect(
      tester.getTopLeft(find.text('Book the deposit for the venue')).dy,
      lessThan(
        tester
            .getTopLeft(find.text('Saturday at ten works for both of us.'))
            .dy,
      ),
    );
  });

  testWidgets('a scheduling waiting row reads "No cost"', (tester) async {
    await pump(tester, [
      home.threadItem(
        'waiting',
        waitingForOwner: true,
        decision: home.pendingDecision(
          description: 'Move the planning call to ten',
          category: 'scheduling',
        ),
      ),
    ]);

    expect(find.text(l10n.threadActionScheduling), findsOneWidget);
    expect(find.text(l10n.threadApprovalNoCost), findsOneWidget);
  });

  testWidgets('a lapsed approval falls back to the latest message and time', (
    tester,
  ) async {
    await pump(tester, [
      home.threadItem(
        'lapsed',
        name: 'Ravi Menon',
        waitingForOwner: false,
        decision: null,
        lastMessageAt: DateTime.utc(2026, 12, 5, 10),
      ),
    ]);

    expect(find.text(l10n.threadStatusWaiting), findsNothing);
    expect(find.text('Move the planning call to ten'), findsNothing);
    expect(find.text('Saturday at ten works for both of us.'), findsOneWidget);
    expect(find.text(l10n.timeHoursAgo(2)), findsOneWidget);
  });

  testWidgets('a long decision ellipsizes at the largest text scale', (
    tester,
  ) async {
    const description =
        'Move the planning call to ten, invite both teams, book the room '
        'with the projector, and send the agenda before the end of the day.';
    await pump(tester, [
      home.threadItem(
        'waiting',
        waitingForOwner: true,
        decision: home.pendingDecision(description: description),
      ),
    ], textScale: 2);

    expect(tester.takeException(), isNull);
    final text = tester.widget<Text>(find.text(description));
    expect(text.maxLines, 2);
    expect(text.overflow, TextOverflow.ellipsis);
  });

  testWidgets('a system notice never becomes the shadow name', (tester) async {
    await pump(tester, [
      home
          .threadItem(
            'owner-shadow',
            kind: 'owner_shadow',
            withCounterpart: false,
          )
          .copyWith(
            lastMessage: ThreadLastMessage(
              message: home
                  .threadMessage('owner-shadow')
                  .copyWith(disclosureLabel: 'System notice'),
            ),
          ),
    ]);

    // The pinned row names the owner's shadow from the shadow read, never
    // from a system disclosure label on the last message (Screen 7).
    expect(find.text('Sable'), findsOneWidget);
    expect(find.text('System notice'), findsNothing);
  });

  testWidgets('Screen 7 keeps one filter row and one search affordance', (
    tester,
  ) async {
    await pump(tester, [
      home.threadItem(
        'waiting',
        waitingForOwner: true,
        decision: home.pendingDecision(),
      ),
    ]);

    expect(find.byType(TextField), findsOneWidget);
    final labels = [
      l10n.conversationsTabActive,
      l10n.conversationsTabWaiting,
      l10n.conversationsTabClosed,
    ];
    final tops = [
      for (final label in labels) tester.getTopLeft(find.text(label)).dy,
    ];
    expect(tops.toSet(), hasLength(1));
  });
}
