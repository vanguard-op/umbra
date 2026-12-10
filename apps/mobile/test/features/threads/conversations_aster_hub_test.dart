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

/// Screen 7's pinned Aster row, With friends section, and entry points
/// (FEAT-004, Flow 12).
void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides(home.FakeHomeApi api) => [
    homeApiProvider.overrideWithValue(api),
    homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
    homeNowProvider.overrideWithValue(homeTestNow),
    isOnlineProvider.overrideWithValue(true),
    sessionStateProvider.overrideWithValue(AsyncData(SignedIn(homeOwner()))),
  ];

  Future<void> pump(WidgetTester tester, home.FakeHomeApi api) async {
    setViewport(tester, size: const Size(393, 852));
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(api).cast(),
        child: homeApp(
          const ConversationsScreen(),
          theme: homeTheme(Brightness.light, 393),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  ThreadListItem ownerShadow({bool waiting = false}) => home.threadItem(
    'thread-owner',
    kind: 'owner_shadow',
    withCounterpart: false,
    waitingForOwner: waiting,
    lastMessageAt: DateTime.utc(2026, 12, 5, 11),
  );

  testWidgets('the shadow row is pinned above the With friends section', (
    tester,
  ) async {
    await pump(
      tester,
      home.FakeHomeApi(
        threads: [
          ownerShadow(),
          home.threadItem('friend-1', name: 'Ravi Menon'),
        ],
      ),
    );

    expect(find.text(l10n.conversationsWithFriends), findsOneWidget);
    expect(find.text('Sable'), findsOneWidget);
    expect(find.text(l10n.conversationsShadowQuiet), findsOneWidget);

    final shadowY = tester.getTopLeft(find.text('Sable')).dy;
    final friendsY = tester
        .getTopLeft(find.text(l10n.conversationsWithFriends))
        .dy;
    expect(shadowY, lessThan(friendsY));
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('the pinned row reads a waiting reply and a waiting approval', (
    tester,
  ) async {
    final api = home.FakeHomeApi(
      threads: [ownerShadow(waiting: true), home.threadItem('friend-1')],
    );
    await pump(tester, api);
    expect(find.text(l10n.conversationsShadowWaitingReply), findsOneWidget);

    final spawned = home.threadItem('friend-1');
    await pump(
      tester,
      home.FakeHomeApi(
        threads: [
          ownerShadow(),
          spawned,
        ],
        proposals: [
          home.homeThreadProposal(
            status: 'confirmed',
            threadId: spawned.thread.id,
          ),
        ],
        approvals: [
          home.approvalItem('approval-1', threadId: spawned.thread.id),
        ],
      ),
    );
    expect(find.text(l10n.conversationsShadowWaitingApproval), findsOneWidget);
  });

  testWidgets('a waiting proposal names the friend on the pinned row', (
    tester,
  ) async {
    await pump(
      tester,
      home.FakeHomeApi(
        threads: [ownerShadow()],
        proposals: [
          home.homeThreadProposal(recipientName: 'Jonas Reed'),
        ],
      ),
    );

    expect(find.text(l10n.conversationsShadowProposalLabel), findsOneWidget);
    expect(
      find.text(l10n.conversationsShadowProposal('Jonas Reed')),
      findsOneWidget,
    );
  });

  testWidgets('a spawned friend thread carries the marker', (tester) async {
    final spawned = home.threadItem('friend-1', name: 'Jonas Reed');
    await pump(
      tester,
      home.FakeHomeApi(
        threads: [ownerShadow(), spawned],
        proposals: [
          home.homeThreadProposal(
            status: 'confirmed',
            recipientName: 'Jonas Reed',
            threadId: spawned.thread.id,
          ),
        ],
      ),
    );

    expect(
      find.text(l10n.conversationsSpawnedThread('Sable')),
      findsOneWidget,
    );
  });

  testWidgets('the empty screen offers Talk to Aster and creates it', (
    tester,
  ) async {
    final api = home.FakeHomeApi();
    await pump(tester, api);

    expect(find.text(l10n.conversationsEmptyHeadline), findsOneWidget);
    expect(find.text(l10n.conversationsTalkToShadow('Sable')), findsWidgets);

    await tester.tap(find.text(l10n.conversationsTalkToShadow('Sable')).last);
    await tester.pumpAndSettle();

    expect(api.createThreadCalls, 1);
  });

  testWidgets('the + action opens the session sheet and starts a session', (
    tester,
  ) async {
    final api = home.FakeHomeApi();
    await pump(tester, api);

    await tester.tap(find.byTooltip(l10n.conversationsSessionsTitle('Sable')));
    await tester.pumpAndSettle();

    expect(find.text(l10n.conversationsNewSession), findsOneWidget);
    expect(find.text(l10n.conversationsSessionsEmpty('Sable')), findsOneWidget);

    await tester.tap(find.text(l10n.conversationsNewSession));
    await tester.pumpAndSettle();

    expect(api.createThreadCalls, 1);
  });

  testWidgets('a failed shadow read keeps the row with a retry', (
    tester,
  ) async {
    final api = home.FakeHomeApi(
      shadowError: true,
      threads: [ownerShadow()],
    );
    await pump(tester, api);

    expect(find.text(l10n.conversationsShadowLoadError), findsOneWidget);
    expect(find.text(l10n.retryLabel), findsWidgets);

    api.shadowError = false;
    await tester.tap(find.text(l10n.retryLabel).first);
    await tester.pumpAndSettle();

    expect(find.text(l10n.conversationsShadowLoadError), findsNothing);
    expect(find.text('Sable'), findsOneWidget);
  });

  testWidgets('With friends empty points at the shadow conversation', (
    tester,
  ) async {
    await pump(tester, home.FakeHomeApi(threads: [ownerShadow()]));

    expect(find.text(l10n.conversationsWithFriends), findsOneWidget);
    expect(find.text(l10n.conversationsFriendsEmpty('Sable')), findsOneWidget);
    expect(find.text(l10n.conversationsShadowQuiet), findsOneWidget);
  });
}
