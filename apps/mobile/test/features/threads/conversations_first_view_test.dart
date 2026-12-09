import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/app/router/app_router.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/threads/presentation/conversations_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../../core/support/fakes.dart';
import '../../ios/support/ios_sweep_harness.dart';
import '../home/support/home_fakes.dart' as home;
import '../home/support/home_screen_harness.dart' show homeTestNow;

/// Screen 7 declares the Empty thread illustration, a headline, and the link
/// to Friends as its empty state. On the mobile reference size that link must
/// be fully visible above the shell's bottom navigation (Screen 7 Empty,
/// apps/mobile/AGENTS.md device classes).
void main() {
  setUpAll(loadSweepFonts);

  Future<void> pumpConversations(
    WidgetTester tester, {
    required SweepDevice device,
    bool dark = false,
    double textScale = 1,
    List<Override> overrides = const [],
  }) async {
    await runSweep(tester, device, () async {
      late GoRouter router;
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            isOnlineProvider.overrideWithValue(true),
            sessionStateProvider.overrideWithValue(
              AsyncData(SignedIn(testUser())),
            ),
            ...overrides,
          ],
          child: Consumer(
            builder: (context, ref, _) {
              router = ref.watch(appRouterProvider);
              return MaterialApp.router(
                routerConfig: router,
                theme: dark
                    ? UmbraTheme.dark(device.tokenClass)
                    : UmbraTheme.light(device.tokenClass),
                localizationsDelegates: AppLocalizations.localizationsDelegates,
                supportedLocales: AppLocalizations.supportedLocales,
                debugShowCheckedModeBanner: false,
                builder: (context, child) => MediaQuery(
                  data: MediaQuery.of(context)
                      .copyWith(textScaler: TextScaler.linear(textScale)),
                  child: child!,
                ),
              );
            },
          ),
        ),
      );
      await pumpSweepFrames(tester, 4);
      router.go('/threads');
      await pumpSweepFrames(tester, 14);
    });
  }

  List<Override> noThreads() => [
    homeApiProvider.overrideWithValue(home.FakeHomeApi()),
    homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
    homeNowProvider.overrideWithValue(homeTestNow),
  ];

  void expectAboveNavigation(WidgetTester tester, String label, Finder finder) {
    final screen = tester.getRect(find.byType(ConversationsScreen));
    final rect = tester.getRect(finder.first);
    expect(
      rect.bottom,
      lessThanOrEqualTo(screen.bottom),
      reason: '$label must sit fully above the bottom navigation',
    );
    expect(rect.top, greaterThanOrEqualTo(screen.top));
  }

  testWidgets('Talk to Aster reaches the first view at 393x852', (tester) async {
    await pumpConversations(
      tester,
      device: SweepDevice.mobile,
      overrides: noThreads(),
    );

    final l10n = AppLocalizations.of(
      tester.element(find.byType(ConversationsScreen)),
    );

    expect(find.text(l10n.conversationsEmptyHeadline), findsOneWidget);
    expect(find.text(l10n.conversationsTalkToShadow('Sable')), findsOneWidget);
    expectAboveNavigation(
      tester,
      'Talk to Sable',
      find.text(l10n.conversationsTalkToShadow('Sable')),
    );
    // With no thread there is nothing to search or filter, so those controls
    // yield the first view to the empty state.
    expect(find.byType(TextField), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Talk to Aster keeps its place in dark mode', (tester) async {
    await pumpConversations(
      tester,
      device: SweepDevice.mobile,
      dark: true,
      overrides: noThreads(),
    );

    final l10n = AppLocalizations.of(
      tester.element(find.byType(ConversationsScreen)),
    );
    expectAboveNavigation(
      tester,
      'Talk to Sable',
      find.text(l10n.conversationsTalkToShadow('Sable')),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('Talk to Aster reaches the tablet first view', (tester) async {
    await pumpConversations(
      tester,
      device: SweepDevice.tablet,
      overrides: noThreads(),
    );

    final l10n = AppLocalizations.of(
      tester.element(find.byType(ConversationsScreen)),
    );
    expectAboveNavigation(
      tester,
      'Talk to Sable',
      find.text(l10n.conversationsTalkToShadow('Sable')),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('the empty composition survives the largest text scale', (
    tester,
  ) async {
    await pumpConversations(
      tester,
      device: SweepDevice.mobile,
      textScale: 2,
      overrides: noThreads(),
    );

    final l10n = AppLocalizations.of(
      tester.element(find.byType(ConversationsScreen)),
    );
    expect(tester.takeException(), isNull);
    expect(find.text(l10n.conversationsEmptyHeadline), findsOneWidget);

    // The empty state scrolls rather than clips when the text grows.
    await tester.drag(
      find.byType(SingleChildScrollView),
      const Offset(0, -600),
    );
    await tester.pump();
    expect(find.text(l10n.conversationsTalkToShadow('Sable')), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
