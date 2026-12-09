import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/friends/data/friends_models.dart';
import 'package:umbra/features/friends/presentation/friend_groups_screen.dart';
import 'package:umbra/features/friends/presentation/group_editor_screen.dart';
import 'package:umbra/features/policy/data/policy_providers.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../policy/support/policy_fakes.dart';
import 'support/friends_fakes.dart';
import 'support/friends_test_harness.dart';

Finder fieldWithLabel(String label) => find.byWidgetPredicate(
  (widget) => widget is TextField && widget.decoration?.labelText == label,
);

void main() {
  Finder createButton(AppLocalizations l10n) =>
      find.widgetWithText(UmbraButton, l10n.friendGroupsCreate);

  FakeFriendsApi groupApiForLayout() => FakeFriendsApi(
    groups: [friendGroup('g1', name: 'Close friends')],
    accepted: [
      friendshipItem(
        'f1',
        status: 'accepted',
        name: 'Ravi Menon',
        counterpartId: 'user-2',
      ),
    ],
    groupMembers: {
      'g1': [friendGroupMember('g1', 'user-2')],
    },
  );

  testWidgets('shows skeleton group rows while groups load', (tester) async {
    final hold = Completer<void>();
    final rig = FriendsTestRig(api: FakeFriendsApi(hold: hold.future));

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/groups',
      ),
      size: friendsMobileSize,
    );
    await tester.pump();

    expect(find.byType(FriendGroupsScreen), findsOneWidget);
    expect(find.byType(UmbraSkeleton), findsWidgets);

    hold.complete();
    await tester.pumpAndSettle();
  });

  testWidgets('empty groups offers Create group', (tester) async {
    final rig = FriendsTestRig();
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/groups',
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendGroupsScreen)),
    );
    expect(find.text(l10n.friendGroupsEmptyTitle), findsOneWidget);
    expect(find.text(l10n.friendGroupsEmptyBody), findsOneWidget);
    expect(createButton(l10n), findsOneWidget);
  });

  testWidgets('lists groups with member counts and opens the editor', (
    tester,
  ) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(
        groups: [
          friendGroup('g1', name: 'Close friends'),
          friendGroup('g2', name: 'Neighbours'),
        ],
        groupMembers: {
          'g1': [
            friendGroupMember('g1', 'user-2'),
            friendGroupMember('g1', 'user-3'),
          ],
          'g2': const [],
        },
      ),
    );
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/groups',
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendGroupsScreen)),
    );
    expect(find.text('Close friends'), findsOneWidget);
    expect(find.text(l10n.friendGroupsMemberCount(2)), findsOneWidget);
    expect(find.text('Neighbours'), findsOneWidget);
    expect(find.text(l10n.friendGroupsNoMembers), findsOneWidget);

    await tester.tap(find.text('Close friends'));
    await tester.pumpAndSettle();
    expect(find.byType(GroupEditorScreen), findsOneWidget);
  });

  testWidgets('a failed group read keeps the inline error and retry', (
    tester,
  ) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(groupsError: true),
      cache: FakeFriendsCache(
        groups: FriendGroupPage(items: [friendGroup('g1')], nextCursor: null),
      ),
    );
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/groups',
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendGroupsScreen)),
    );
    expect(find.text(l10n.friendGroupsLoadError), findsOneWidget);
    expect(find.text(l10n.retryLabel), findsOneWidget);
    expect(find.text('Close friends'), findsOneWidget);
  });

  testWidgets('offline groups come from the cache and creation is paused', (
    tester,
  ) async {
    final rig = FriendsTestRig(
      online: false,
      cache: FakeFriendsCache(
        groups: FriendGroupPage(items: [friendGroup('g1')], nextCursor: null),
      ),
    );
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/groups',
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendGroupsScreen)),
    );
    expect(find.text(l10n.friendGroupsOffline), findsOneWidget);
    expect(find.text('Close friends'), findsOneWidget);
    final create = tester.widget<UmbraButton>(createButton(l10n));
    expect(create.onPressed, isNull);
    expect(rig.api.groupCalls, 0);
  });

  testWidgets('Create group names a group and opens its editor', (
    tester,
  ) async {
    final rig = FriendsTestRig();
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/groups',
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendGroupsScreen)),
    );
    await tester.tap(createButton(l10n));
    await tester.pumpAndSettle();

    await tester.enterText(
      fieldWithLabel(l10n.friendGroupsNameLabel),
      '  Neighbours  ',
    );
    await tester.pump();
    final save = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.friendGroupsSave),
    );
    expect(save.onPressed, isNotNull);
    await tester.tap(find.widgetWithText(UmbraButton, l10n.friendGroupsSave));
    await tester.pumpAndSettle();

    expect(rig.api.createdGroupNames, ['Neighbours']);
    expect(find.byType(GroupEditorScreen), findsOneWidget);
    expect(find.text('Neighbours'), findsWidgets);
  });

  testWidgets('the tablet dark layout keeps the rows and editor readable', (
    tester,
  ) async {
    final rig = FriendsTestRig(api: groupApiForLayout());
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: [
          ...rig.overrides,
          policyApiProvider.overrideWithValue(FakePolicyApi()),
          policyCacheProvider.overrideWithValue(FakePolicyCache()),
        ],
        initialLocation: '/friends/groups',
        brightness: Brightness.dark,
      ),
      size: friendsTabletSize,
    );
    await tester.pumpAndSettle();

    expect(find.text('Close friends'), findsOneWidget);
    await tester.tap(find.text('Close friends'));
    await tester.pumpAndSettle();

    expect(find.byType(GroupEditorScreen), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('a duplicate group name is rejected inline and names it', (
    tester,
  ) async {
    final rig = FriendsTestRig(
      api: FakeFriendsApi(groups: [friendGroup('g1', name: 'Close friends')]),
    );
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/groups',
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendGroupsScreen)),
    );
    await tester.tap(find.byTooltip(l10n.friendGroupsCreate));
    await tester.pumpAndSettle();

    await tester.enterText(
      fieldWithLabel(l10n.friendGroupsNameLabel),
      ' close FRIENDS ',
    );
    await tester.pump();

    expect(
      find.text(l10n.friendGroupsNameDuplicate('Close friends')),
      findsOneWidget,
    );
    final save = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.friendGroupsSave),
    );
    expect(save.onPressed, isNull);
    expect(rig.api.createGroupCalls, 0);
  });
}
