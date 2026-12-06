import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/friends/data/friends_models.dart';
import 'package:umbra/features/friends/presentation/friend_requests_screen.dart';
import 'package:umbra/features/friends/presentation/friends_screen.dart';
import 'package:umbra/features/friends/presentation/invite_friend_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/friends_fakes.dart';
import 'support/friends_test_harness.dart';

void main() {
  testWidgets('shows skeleton rows while friends load', (tester) async {
    final hold = Completer<void>();
    final rig = FriendsTestRig(api: FakeFriendsApi(hold: hold.future));

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
    );
    await tester.pump();

    expect(find.byType(UmbraSkeleton), findsWidgets);

    hold.complete();
    await tester.pumpAndSettle();
  });

  testWidgets('empty friends carries the illustration and invite action', (
    tester,
  ) async {
    final rig = FriendsTestRig();
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    expect(find.text(l10n.friendsEmptyHeadline), findsOneWidget);
    expect(find.text(l10n.friendsEmptyBody), findsOneWidget);
    expect(find.text(l10n.friendsInviteAction), findsOneWidget);
    expect(find.byType(SvgPicture), findsOneWidget);
    expect(find.text(l10n.friendsRequestsNone), findsOneWidget);
  });

  testWidgets('empty friends uses the dark illustration in the dark theme', (
    tester,
  ) async {
    final rig = FriendsTestRig();
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        brightness: Brightness.dark,
        friendsLanding: const FriendsScreen(),
      ),
    );
    await tester.pumpAndSettle();

    final svg = tester.widget<SvgPicture>(find.byType(SvgPicture));
    expect(
      (svg.bytesLoader as SvgAssetLoader).assetName,
      'assets/empty-friend/dark.svg',
    );
  });

  testWidgets('lists friends with the consent state as the anchor', (
    tester,
  ) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(
        accepted: [
          friendshipItem(
            'f1',
            status: 'accepted',
            consent: 'none',
            name: 'Ravi Menon',
          ),
          friendshipItem(
            'f2',
            status: 'accepted',
            consent: 'persistent',
            name: 'Lina Park',
          ),
        ],
        pending: [friendshipItem('p1', status: 'pending', name: 'Jonas Weber')],
        groups: [friendGroup('g1', name: 'Close friends')],
      ),
    );

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('Lina Park'), findsOneWidget);
    expect(find.text(l10n.consentBadgeNone), findsOneWidget);
    expect(find.text(l10n.consentBadgePersistent), findsOneWidget);
    expect(find.text(l10n.friendsConnectionCount(2)), findsOneWidget);
    expect(find.text(l10n.friendsRequestsPending(1)), findsOneWidget);
    expect(find.text('Close friends'), findsOneWidget);
  });

  testWidgets('request link and invite action open their destinations', (
    tester,
  ) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(
        pending: [friendshipItem('p1', status: 'pending', name: 'Jonas Weber')],
      ),
    );

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    await tester.tap(find.text(l10n.friendsRequestsLabel));
    await tester.pumpAndSettle();
    expect(find.byType(FriendRequestsScreen), findsOneWidget);

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip(l10n.friendsInviteAction));
    await tester.pumpAndSettle();
    expect(find.byType(InviteFriendScreen), findsOneWidget);
  });

  testWidgets('offline keeps the cached list behind a stale notice', (
    tester,
  ) async {
    final cache = FakeFriendsCache(
      accepted: FriendshipPage(
        items: [
          friendshipItem(
            'f1',
            status: 'accepted',
            consent: 'one_time',
            name: 'Ravi Menon',
          ),
        ],
        nextCursor: null,
      ),
    );
    final rig = FriendsTestRig(online: false, cache: cache);

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    expect(find.text(l10n.friendsOfflineNotice), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text(l10n.consentBadgeOneTime), findsOneWidget);
  });

  testWidgets('a failed friend section keeps the group section usable', (
    tester,
  ) async {
    final accepted = friendshipItem(
      'f1',
      status: 'accepted',
      consent: 'none',
      name: 'Ravi Menon',
    );
    final group = friendGroup('g1', name: 'Close friends');
    final cache = FakeFriendsCache(
      accepted: FriendshipPage(items: [accepted], nextCursor: null),
      groups: FriendGroupPage(items: [group], nextCursor: null),
    );
    final api = FakeFriendsApi(
      accepted: [accepted],
      groups: [group],
      acceptedError: true,
      groupsError: true,
    );
    final rig = FriendsTestRig(api: api, cache: cache);

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
      size: const Size(390, 1400),
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    expect(find.text(l10n.friendsListError), findsOneWidget);
    expect(find.text(l10n.friendsGroupsError), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('Close friends'), findsOneWidget);

    api.acceptedError = false;
    await tester.tap(find.widgetWithText(UmbraButton, l10n.retryLabel).first);
    await tester.pumpAndSettle();

    expect(find.text(l10n.friendsListError), findsNothing);
    expect(find.text(l10n.friendsGroupsError), findsOneWidget);
  });

  testWidgets('tablet dark layout renders without overflow', (tester) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(
        accepted: [
          friendshipItem(
            'f1',
            status: 'accepted',
            consent: 'persistent',
            name: 'Ravi Menon',
          ),
        ],
        groups: [friendGroup('g1', name: 'Close friends')],
      ),
    );

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        brightness: Brightness.dark,
        friendsLanding: const FriendsScreen(),
      ),
      size: friendsTabletSize,
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('Close friends'), findsOneWidget);
    expect(find.byType(ListView), findsNWidgets(2));
  });
}
