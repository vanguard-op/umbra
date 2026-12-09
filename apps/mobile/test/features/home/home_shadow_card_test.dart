import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/home/data/home_models.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/home/presentation/home_screen.dart';
import 'package:umbra/features/home/presentation/widgets/home_shadow_card.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/home_fakes.dart';
import 'support/home_screen_harness.dart';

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
    double textScale = 1,
  }) async {
    setViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: providers.cast(),
        child: homeApp(
          const HomeScreen(),
          theme: homeTheme(brightness, size.width),
          textScale: textScale,
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  ThreadListItem ownerShadowItem({String body = 'Noted.'}) {
    return ThreadListItem(
      thread: threadEntity(
        'thread-owner',
        kind: 'owner_shadow',
        lastMessageAt: DateTime.utc(2026, 12, 5, 11),
      ),
      lastMessage: ThreadLastMessage(
        message: threadMessage(
          'thread-owner',
          body: body,
          createdAt: DateTime.utc(2026, 12, 5, 11),
        ),
      ),
      waitingForOwner: false,
      pendingDecision: null,
    );
  }

  testWidgets('the Start state names the shadow and opens the conversation', (
    tester,
  ) async {
    final api = FakeHomeApi(
      shadow: const HomeShadow(id: 'shadow-1', name: 'Sable'),
    );
    await pump(tester, providers: overrides(api: api));

    expect(find.byType(HomeShadowCard), findsOneWidget);
    expect(find.text('Sable'), findsOneWidget);
    expect(find.text(l10n.homeShadowHeading), findsOneWidget);
    expect(find.text(l10n.homeShadowStart('Sable')), findsOneWidget);
    expect(find.text(l10n.homeEmptyHeadline), findsOneWidget);

    await tester.tap(find.text(l10n.homeShadowStartAction));
    await tester.pumpAndSettle();

    expect(api.createThreadCalls, 1);
    expect(find.text(l10n.homeShadowDefault('Sable')), findsOneWidget);
    expect(find.text(l10n.homeShadowOpenAction), findsOneWidget);
  });

  testWidgets('the Default state opens an existing conversation', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          shadow: const HomeShadow(id: 'shadow-1', name: 'Sable'),
          threads: [ownerShadowItem()],
        ),
      ),
    );

    expect(find.text(l10n.homeShadowDefault('Sable')), findsOneWidget);
    // The owner-shadow thread belongs to the card, not the active-thread list,
    // so Home still reads as empty.
    expect(find.text(l10n.homeThreadsHeading), findsNothing);
    expect(find.text(l10n.homeEmptyHeadline), findsOneWidget);
  });

  testWidgets('the Proposal state carries the statement, kind, and shadow', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          shadow: const HomeShadow(id: 'shadow-1', name: 'Sable'),
          threads: [ownerShadowItem()],
          memories: [
            homeProposal(
              content: 'Prefers morning calls.',
              sourceThreadId: 'thread-owner',
            ),
          ],
        ),
      ),
    );

    expect(find.text('Prefers morning calls.'), findsOneWidget);
    expect(find.text(l10n.homeShadowProposal), findsOneWidget);
    expect(find.text(l10n.memoryKindPreference), findsOneWidget);
    expect(find.text(l10n.memoryStatusProposed), findsOneWidget);
    expect(find.text(l10n.homeShadowProposalAction), findsOneWidget);
    expect(find.text(l10n.homeEmptyHeadline), findsNothing);
  });

  testWidgets('the Thread proposal state names the friend and the shadow', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          shadow: const HomeShadow(id: 'shadow-1', name: 'Sable'),
          threads: [ownerShadowItem()],
          proposals: [
            homeThreadProposal(recipientName: 'Jonas Reed'),
          ],
        ),
      ),
    );

    expect(find.text(l10n.homeShadowThreadProposalLabel), findsOneWidget);
    expect(find.text('Jonas Reed'), findsOneWidget);
    expect(
      find.text(l10n.homeShadowThreadProposal('Jonas Reed')),
      findsOneWidget,
    );
    expect(find.text(l10n.homeShadowThreadProposalAction), findsOneWidget);
    expect(find.text(l10n.homeEmptyHeadline), findsNothing);
  });

  testWidgets('a failed shadow read retries in place', (tester) async {
    final api = FakeHomeApi(shadowError: true);
    await pump(tester, providers: overrides(api: api));

    expect(find.text(l10n.homeShadowError), findsOneWidget);

    api.shadowError = false;
    await tester.tap(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();

    expect(find.text(l10n.homeShadowError), findsNothing);
    expect(find.text(l10n.homeShadowHeading), findsOneWidget);
  });

  testWidgets('a failed memory read keeps the card usable', (tester) async {
    final api = FakeHomeApi(memoriesError: true);
    await pump(tester, providers: overrides(api: api));

    // The shadow read succeeded, so the card still names it and offers the
    // start action while the memory section explains its retry.
    expect(find.text(l10n.homeShadowStart('Sable')), findsOneWidget);
    expect(find.text(l10n.homeShadowError), findsOneWidget);

    api.memoriesError = false;
    await tester.ensureVisible(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();

    expect(find.text(l10n.homeShadowError), findsNothing);
    expect(find.text(l10n.homeShadowStartAction), findsOneWidget);
  });

  testWidgets('the card survives the largest text scale', (tester) async {
    await pump(
      tester,
      size: const Size(390, 1600),
      textScale: 2,
      providers: overrides(
        api: FakeHomeApi(
          shadow: const HomeShadow(id: 'shadow-1', name: 'Sable'),
          threads: [ownerShadowItem()],
          memories: [homeProposal(sourceThreadId: 'thread-owner')],
        ),
      ),
    );
    expect(tester.takeException(), isNull);
    expect(find.text(l10n.homeShadowHeading), findsOneWidget);
  });

  testWidgets('the card composes at mobile and tablet in both themes', (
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
            shadow: const HomeShadow(id: 'shadow-1', name: 'Sable'),
            threads: [ownerShadowItem()],
            memories: [homeProposal(sourceThreadId: 'thread-owner')],
          ),
        ),
      );
      expect(tester.takeException(), isNull);
      expect(find.text(l10n.homeShadowHeading), findsOneWidget);
    }
  });
}
