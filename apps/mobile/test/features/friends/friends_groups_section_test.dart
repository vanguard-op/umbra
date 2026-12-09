import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/friends/presentation/friend_groups_screen.dart';
import 'package:umbra/features/friends/presentation/friends_screen.dart';
import 'package:umbra/features/friends/presentation/group_editor_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/friends_fakes.dart';
import 'support/friends_test_harness.dart';

Finder fieldWithLabel(String label) => find.byWidgetPredicate(
  (widget) => widget is TextField && widget.decoration?.labelText == label,
);

void main() {
  FakeFriendsApi groupApi() => FakeFriendsApi(
    groups: [friendGroup('g1', name: 'Close friends')],
    groupMembers: {
      'g1': [
        friendGroupMember('g1', 'user-2'),
        friendGroupMember('g1', 'user-3'),
      ],
    },
  );

  testWidgets('the group section shows counts and opens the group list', (
    tester,
  ) async {
    final rig = FriendsTestRig(api: groupApi());
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    final groupName = find.text('Close friends');
    await tester.ensureVisible(groupName);
    await tester.pumpAndSettle();
    expect(find.text(l10n.friendGroupsMemberCount(2)), findsOneWidget);

    await tester.tap(groupName);
    await tester.pumpAndSettle();
    expect(find.byType(FriendGroupsScreen), findsOneWidget);
  });

  testWidgets('Manage groups opens the group list', (tester) async {
    final rig = FriendsTestRig(api: groupApi());
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    final manage = find.text(l10n.friendGroupsManage);
    await tester.ensureVisible(manage);
    await tester.pumpAndSettle();
    await tester.tap(manage);
    await tester.pumpAndSettle();

    expect(find.byType(FriendGroupsScreen), findsOneWidget);
  });

  testWidgets('Create group from Friends opens the new group editor', (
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
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(
      tester.element(find.byType(FriendsScreen)),
    );
    final create = find.widgetWithText(UmbraButton, l10n.friendGroupsCreate);
    await tester.ensureVisible(create);
    await tester.pumpAndSettle();
    await tester.tap(create);
    await tester.pumpAndSettle();

    await tester.enterText(
      fieldWithLabel(l10n.friendGroupsNameLabel),
      'Neighbours',
    );
    await tester.pump();
    await tester.tap(find.widgetWithText(UmbraButton, l10n.friendGroupsSave));
    await tester.pumpAndSettle();

    expect(rig.api.createdGroupNames, ['Neighbours']);
    expect(find.byType(GroupEditorScreen), findsOneWidget);
  });
}
