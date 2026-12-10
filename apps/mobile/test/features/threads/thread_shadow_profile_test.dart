import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/threads/data/thread_models.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/features/threads/presentation/widgets/thread_app_bar.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/thread_fakes.dart';
import 'support/thread_screen_harness.dart';

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides({FakeThreadApi? api}) {
    return [
      threadApiProvider.overrideWithValue(api ?? FakeThreadApi()),
      threadCacheProvider.overrideWithValue(FakeThreadCache()),
      threadNowProvider.overrideWithValue(threadTestNow),
      isOnlineProvider.overrideWithValue(true),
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

  Future<void> openProfile(WidgetTester tester) async {
    await tester.tap(find.byKey(ThreadAppBar.identityKey));
    await tester.pumpAndSettle();
  }

  testWidgets('the header identity opens a friend shadow profile with its '
      'name, owner, automated line, consent, and voice', (tester) async {
    final semantics = tester.ensureSemantics();
    await pump(tester, providers: overrides());

    expect(
      find.bySemanticsLabel(l10n.threadProfileOpen('Ravi Menon')),
      findsOneWidget,
    );
    await openProfile(tester);

    expect(find.text(l10n.threadProfileTitle), findsOneWidget);
    expect(find.text("Ravi Menon's shadow"), findsOneWidget);
    expect(find.text(l10n.threadProfileActsFor('Ravi Menon')), findsOneWidget);
    expect(
      find.text(
        l10n.threadProfileAutomatedFriend("Ravi Menon's shadow", 'Ravi Menon'),
      ),
      findsOneWidget,
    );
    expect(find.text(l10n.threadProfileConsentTitle), findsOneWidget);
    expect(find.text(l10n.consentBadgePersistent), findsOneWidget);
    expect(
      find.text(l10n.threadProfileYourVoiceWith('Ravi Menon')),
      findsOneWidget,
    );
    // Moderation lives only in the thread menu.
    expect(find.text(l10n.threadReport), findsNothing);
    expect(find.text(l10n.threadBlockMenu('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadWithdraw), findsNothing);
    semantics.dispose();
  });

  testWidgets(
    'consent none shows no shadow contact and keeps the voice entry',
    (tester) async {
      await pump(
        tester,
        providers: overrides(
          api: FakeThreadApi(
            friendships: threadFriendshipPage(shadowConsent: 'none'),
          ),
        ),
      );
      await openProfile(tester);

      expect(find.text(l10n.consentBadgeNone), findsOneWidget);
      expect(
        find.text(l10n.threadProfileYourVoiceWith('Ravi Menon')),
        findsOneWidget,
      );
      expect(find.text(l10n.threadReport), findsNothing);
      expect(find.text(l10n.threadBlockMenu('Ravi Menon')), findsNothing);
      expect(find.text(l10n.threadWithdraw), findsNothing);
    },
  );

  testWidgets('a blocked friend keeps the consent state and voice without a '
      'moderation action', (tester) async {
    await pump(
      tester,
      providers: overrides(api: FakeThreadApi(blocks: [threadBlock()])),
    );
    await openProfile(tester);

    expect(find.text(l10n.threadProfileConsentTitle), findsOneWidget);
    expect(
      find.text(l10n.threadProfileYourVoiceWith('Ravi Menon')),
      findsOneWidget,
    );
    expect(find.text(l10n.threadReport), findsNothing);
    expect(find.text(l10n.threadUnblockMenu('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadBlockMenu('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadWithdraw), findsNothing);
  });

  testWidgets('an ended friendship names the shadow, notes the ending, and '
      'offers no contact or voice entry', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeThreadApi(
          detail: threadDetail(status: 'closed'),
          friendships: const ThreadFriendshipPage(items: []),
        ),
      ),
    );
    await openProfile(tester);

    expect(find.text("Ravi Menon's shadow"), findsOneWidget);
    expect(find.text(l10n.threadProfileEnded), findsOneWidget);
    expect(find.text(l10n.threadProfileConsentTitle), findsNothing);
    expect(
      find.text(l10n.threadProfileYourVoiceWith('Ravi Menon')),
      findsNothing,
    );
    expect(find.text(l10n.threadReport), findsNothing);
    expect(find.text(l10n.threadBlockMenu('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadWithdraw), findsNothing);
  });

  testWidgets('an unavailable contact notes the state without a moderation '
      'action', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeThreadApi(
          friendships: threadFriendshipPage(status: 'blocked'),
        ),
      ),
    );
    await openProfile(tester);

    expect(find.text(l10n.threadProfileUnavailable), findsOneWidget);
    expect(find.text(l10n.threadProfileConsentTitle), findsOneWidget);
    expect(find.text(l10n.threadReport), findsNothing);
    expect(find.text(l10n.threadWithdraw), findsNothing);
    expect(find.text(l10n.threadBlockMenu('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadUnblockMenu('Ravi Menon')), findsNothing);
  });

  testWidgets('an owner-shadow profile acts for the owner and offers voice '
      'settings without moderation actions', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeThreadApi(
          detail: threadDetail(kind: 'owner_shadow'),
          messages: [],
        ),
      ),
    );
    await openProfile(tester);

    expect(find.text("Dana's shadow"), findsWidgets);
    expect(
      find.text(l10n.threadProfileActsFor('Dana Whitfield')),
      findsOneWidget,
    );
    expect(find.text(l10n.threadProfileAutomatedOwner), findsOneWidget);
    expect(find.text(l10n.threadProfileYourVoice), findsOneWidget);
    expect(
      find.textContaining(l10n.threadProfileVoiceSettings),
      findsOneWidget,
    );
    expect(find.text(l10n.threadProfileConsentTitle), findsNothing);
    expect(find.text(l10n.threadReport), findsNothing);
    expect(find.text(l10n.threadBlockMenu('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadWithdraw), findsNothing);
  });

  testWidgets('the owner-shadow voice settings action opens Settings', (
    tester,
  ) async {
    final router = GoRouter(
      initialLocation: '/threads/thread-1',
      routes: [
        GoRoute(
          path: '/threads/:threadId',
          builder: (context, state) =>
              ThreadScreen(threadId: state.pathParameters['threadId']!),
        ),
        GoRoute(
          path: '/settings',
          builder: (context, state) =>
              const Scaffold(body: Text('settings destination')),
        ),
      ],
    );
    setThreadViewport(tester);
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(
          api: FakeThreadApi(
            detail: threadDetail(kind: 'owner_shadow'),
            messages: [],
          ),
        ).cast(),
        child: MaterialApp.router(
          theme: threadTheme(Brightness.light, 390),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          routerConfig: router,
        ),
      ),
    );
    await tester.pumpAndSettle();
    await openProfile(tester);

    await tester.tap(find.text(l10n.threadProfileYourVoice));
    await tester.pumpAndSettle();

    expect(find.text('settings destination'), findsOneWidget);
  });

  testWidgets('a failed contact read keeps the names and automated line and '
      'offers no contact or voice entry until retry succeeds', (tester) async {
    final api = FakeThreadApi(friendshipsError: const NetworkFailure());
    await pump(tester, providers: overrides(api: api));
    await openProfile(tester);

    expect(find.text("Ravi Menon's shadow"), findsOneWidget);
    expect(find.text(l10n.threadProfileActsFor('Ravi Menon')), findsOneWidget);
    expect(
      find.text(
        l10n.threadProfileAutomatedFriend("Ravi Menon's shadow", 'Ravi Menon'),
      ),
      findsOneWidget,
    );
    expect(find.text(l10n.threadProfileErrorTitle), findsOneWidget);
    expect(find.text(l10n.threadActionRetry), findsOneWidget);
    expect(find.text(l10n.threadProfileConsentTitle), findsNothing);
    expect(
      find.text(l10n.threadProfileYourVoiceWith('Ravi Menon')),
      findsNothing,
    );
    expect(find.text(l10n.threadReport), findsNothing);
    expect(find.text(l10n.threadBlockMenu('Ravi Menon')), findsNothing);
    expect(find.text(l10n.threadWithdraw), findsNothing);

    api.friendshipsError = null;
    await tester.tap(find.text(l10n.threadActionRetry));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadProfileErrorTitle), findsNothing);
    expect(find.text(l10n.threadProfileConsentTitle), findsOneWidget);
    expect(
      find.text(l10n.threadProfileYourVoiceWith('Ravi Menon')),
      findsOneWidget,
    );
    expect(find.text(l10n.threadReport), findsNothing);
  });

  testWidgets('the profile composes at mobile and tablet in both themes', (
    tester,
  ) async {
    for (final size in [const Size(390, 844), const Size(834, 1112)]) {
      for (final brightness in [Brightness.light, Brightness.dark]) {
        await pump(
          tester,
          providers: overrides(),
          size: size,
          brightness: brightness,
        );
        await openProfile(tester);
        expect(find.text(l10n.threadProfileTitle), findsOneWidget);
        expect(find.text(l10n.threadProfileConsentTitle), findsOneWidget);
        expect(tester.takeException(), isNull);
        Navigator.of(tester.element(find.byType(ThreadScreen))).pop();
        await tester.pumpAndSettle();
      }
    }
  });
}
