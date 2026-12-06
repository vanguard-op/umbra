import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/friends/data/friends_models.dart';
import 'package:umbra/features/friends/presentation/friends_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/friends_fakes.dart';
import 'support/friends_test_harness.dart';

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  Future<void> pumpFriends(
    WidgetTester tester, {
    required FakeFriendsApi api,
    FakeFriendsCache? cache,
    bool online = true,
    Brightness brightness = Brightness.light,
    Size size = friendsMobileSize,
  }) async {
    final rig = FriendsTestRig(api: api, cache: cache, online: online);
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        brightness: brightness,
        friendsLanding: const FriendsScreen(),
      ),
      size: size,
    );
    await tester.pumpAndSettle();
  }

  testWidgets('a friend the viewer blocked shows the blocked badge and '
      'Unblock in place of consent', (tester) async {
    final api = FakeFriendsApi(
      blocked: [
        friendshipItem(
          'f1',
          status: 'blocked',
          consent: 'none',
          name: 'Ravi Menon',
        ),
      ],
      blocks: [friendBlock()],
    );
    await pumpFriends(tester, api: api);

    expect(find.text(l10n.friendsBlockedBadge), findsOneWidget);
    expect(find.text(l10n.consentBadgeNone), findsNothing);
    expect(find.text(l10n.friendsUnblock), findsOneWidget);
    expect(find.text(l10n.friendsBlockedOn('Dec 5, 2026')), findsOneWidget);
  });

  testWidgets('unblocking restores the friend with consent none', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      blocked: [
        friendshipItem(
          'f1',
          status: 'blocked',
          consent: 'none',
          name: 'Ravi Menon',
        ),
      ],
      blocks: [friendBlock()],
    );
    await pumpFriends(tester, api: api);

    await tester.tap(find.widgetWithText(TextButton, l10n.friendsUnblock));
    await tester.pumpAndSettle();

    expect(api.unblockCalls, 1);
    expect(find.text(l10n.friendsUnblockSaved('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.friendsBlockedBadge), findsNothing);
    expect(find.text(l10n.consentBadgeNone), findsOneWidget);
  });

  testWidgets('a friend who blocked the viewer reads as unavailable with no '
      'block label and no menu', (tester) async {
    final api = FakeFriendsApi(
      blocked: [
        friendshipItem(
          'f1',
          status: 'blocked',
          consent: 'none',
          name: 'Ravi Menon',
        ),
      ],
    );
    await pumpFriends(tester, api: api);

    expect(find.text(l10n.consentBadgeNone), findsOneWidget);
    expect(find.text(l10n.friendsUnavailableNote), findsOneWidget);
    expect(find.text(l10n.friendsBlockedBadge), findsNothing);
    expect(find.text(l10n.friendsUnblock), findsNothing);
    expect(
      find.byTooltip(l10n.friendsBlockMenuLabel('Ravi Menon')),
      findsNothing,
    );
  });

  testWidgets('blocking from the friend menu asks first and then updates the '
      'row', (tester) async {
    final api = FakeFriendsApi(
      accepted: [
        friendshipItem(
          'f1',
          status: 'accepted',
          consent: 'persistent',
          name: 'Ravi Menon',
        ),
      ],
    );
    await pumpFriends(tester, api: api);

    await tester.tap(find.byTooltip(l10n.friendsBlockMenuLabel('Ravi Menon')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.friendsBlock));
    await tester.pumpAndSettle();

    expect(find.text(l10n.friendsBlockTitle('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.friendsBlockBody), findsOneWidget);

    await tester.tap(find.text(l10n.friendsBlockConfirm));
    await tester.pumpAndSettle();

    expect(api.blockCalls, 1);
    expect(find.text(l10n.friendsBlockSaved('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.friendsBlockedBadge), findsOneWidget);
    expect(find.text(l10n.consentBadgePersistent), findsNothing);
  });

  testWidgets('a failed block keeps the dialog open and the row unchanged', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [
        friendshipItem(
          'f1',
          status: 'accepted',
          consent: 'persistent',
          name: 'Ravi Menon',
        ),
      ],
      blockError: true,
    );
    await pumpFriends(tester, api: api);

    await tester.tap(find.byTooltip(l10n.friendsBlockMenuLabel('Ravi Menon')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.friendsBlock));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.friendsBlockConfirm));
    await tester.pumpAndSettle();

    expect(find.text(l10n.friendsBlockTitle('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.friendsBlockError), findsOneWidget);
    expect(find.text(l10n.consentBadgePersistent), findsOneWidget);
  });

  testWidgets('a failed unblock leaves the row blocked with an inline error', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      blocked: [
        friendshipItem(
          'f1',
          status: 'blocked',
          consent: 'none',
          name: 'Ravi Menon',
        ),
      ],
      blocks: [friendBlock()],
      unblockError: true,
    );
    await pumpFriends(tester, api: api);

    await tester.tap(find.widgetWithText(TextButton, l10n.friendsUnblock));
    await tester.pumpAndSettle();

    expect(find.text(l10n.friendsUnblockError), findsOneWidget);
    expect(find.text(l10n.friendsBlockedBadge), findsOneWidget);
  });

  testWidgets('offline keeps the cached block state behind the stale notice', (
    tester,
  ) async {
    final cache = FakeFriendsCache(
      blocked: FriendshipPage(
        items: [
          friendshipItem(
            'f1',
            status: 'blocked',
            consent: 'none',
            name: 'Ravi Menon',
          ),
        ],
        nextCursor: null,
      ),
      blocks: BlockPage(items: [friendBlock()], nextCursor: null),
    );
    await pumpFriends(
      tester,
      api: FakeFriendsApi(),
      cache: cache,
      online: false,
    );

    expect(find.text(l10n.friendsOfflineNotice), findsOneWidget);
    expect(find.text(l10n.friendsBlockedBadge), findsOneWidget);
    expect(find.text(l10n.friendsUnblock), findsOneWidget);
  });

  testWidgets('blocked and unavailable rows compose at mobile and tablet in '
      'both themes', (tester) async {
    for (final entry in <(Size, Brightness)>[
      (friendsMobileSize, Brightness.light),
      (friendsMobileSize, Brightness.dark),
      (friendsTabletSize, Brightness.light),
      (friendsTabletSize, Brightness.dark),
    ]) {
      await pumpFriends(
        tester,
        size: entry.$1,
        brightness: entry.$2,
        api: FakeFriendsApi(
          accepted: [
            friendshipItem(
              'f1',
              status: 'accepted',
              consent: 'persistent',
              name: 'Ravi Menon',
              counterpartId: 'user-10',
            ),
          ],
          blocked: [
            friendshipItem(
              'f2',
              status: 'blocked',
              consent: 'none',
              name: 'Lina Park',
              counterpartId: 'user-11',
            ),
            friendshipItem(
              'f3',
              status: 'blocked',
              consent: 'none',
              name: 'Jonas Weber',
              counterpartId: 'user-12',
            ),
          ],
          blocks: [friendBlock(blockedUserId: 'user-11')],
        ),
      );
      expect(tester.takeException(), isNull);
      expect(find.text(l10n.friendsBlockedBadge), findsOneWidget);
      expect(find.text(l10n.friendsUnavailableNote), findsOneWidget);
    }
  });
}
