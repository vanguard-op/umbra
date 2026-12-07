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
import 'package:umbra/features/friends/data/friends_providers.dart';
import 'package:umbra/features/friends/presentation/friends_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../../core/support/fakes.dart';
import '../../ios/support/ios_sweep_harness.dart';
import 'support/friends_fakes.dart';

/// Screen 9 declares the Groups block as part of the empty Friends page. At
/// the mobile reference size the whole block, including the groups helper
/// text, must sit above the shell's bottom navigation (Screen 9 Empty,
/// apps/mobile/AGENTS.md device classes).
void main() {
  setUpAll(loadSweepFonts);

  Future<void> pumpFriends(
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
      router.go('/friends');
      await pumpSweepFrames(tester, 14);
    });
  }

  List<Override> emptyFriends() => [
    friendsApiProvider.overrideWithValue(FakeFriendsApi()),
    friendsCacheProvider.overrideWithValue(FakeFriendsCache()),
    friendsNowProvider.overrideWithValue(friendsTestNow),
  ];

  void expectAboveNavigation(WidgetTester tester, String label, Finder finder) {
    final viewport = tester.getRect(
      find.ancestor(of: finder, matching: find.byType(ListView)).first,
    );
    final rect = tester.getRect(finder.first);
    expect(
      rect.bottom,
      lessThanOrEqualTo(viewport.bottom),
      reason: '$label must sit fully above the bottom navigation',
    );
    expect(rect.top, greaterThanOrEqualTo(viewport.top));
  }

  testWidgets('the empty Groups block reaches the first view at 393x852', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      device: SweepDevice.mobile,
      overrides: emptyFriends(),
    );

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );

    expect(find.text(l10n.friendsGroupsHeading), findsOneWidget);
    expect(find.text(l10n.friendsGroupsHint), findsOneWidget);
    expect(find.text(l10n.friendsGroupsEmpty), findsOneWidget);

    for (final (label, text) in [
      ('empty headline', l10n.friendsEmptyHeadline),
      ('invite action', l10n.friendsInviteAction),
      ('groups heading', l10n.friendsGroupsHeading),
      ('groups hint', l10n.friendsGroupsHint),
      ('groups body', l10n.friendsGroupsEmpty),
    ]) {
      expectAboveNavigation(tester, label, find.text(text));
    }
    expect(tester.takeException(), isNull);
  });

  testWidgets('the empty Groups block keeps its place in dark mode', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      device: SweepDevice.mobile,
      dark: true,
      overrides: emptyFriends(),
    );

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    expectAboveNavigation(
      tester,
      'groups heading',
      find.text(l10n.friendsGroupsHeading),
    );
    expectAboveNavigation(
      tester,
      'groups body',
      find.text(l10n.friendsGroupsEmpty),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('the empty Groups block reaches the tablet first view', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      device: SweepDevice.tablet,
      overrides: emptyFriends(),
    );

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    expect(find.text(l10n.friendsGroupsHeading), findsOneWidget);
    expectAboveNavigation(
      tester,
      'groups heading',
      find.text(l10n.friendsGroupsHeading),
    );
    expectAboveNavigation(
      tester,
      'groups body',
      find.text(l10n.friendsGroupsEmpty),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('the composition survives the largest text scale', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      device: SweepDevice.mobile,
      textScale: 2,
      overrides: emptyFriends(),
    );

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    expect(tester.takeException(), isNull);
    expect(find.text(l10n.friendsEmptyHeadline), findsOneWidget);
    expect(find.text(l10n.friendsInviteAction), findsOneWidget);

    // The page scrolls rather than clips, so the Groups block stays reachable.
    await tester.drag(find.byType(ListView).first, const Offset(0, -600));
    await tester.pump();
    expect(find.text(l10n.friendsGroupsHeading), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
