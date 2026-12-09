import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/friends/data/friends_models.dart';
import 'package:umbra/features/friends/presentation/friend_groups_screen.dart';
import 'package:umbra/features/friends/presentation/group_editor_screen.dart';
import 'package:umbra/features/friends/presentation/widgets/group_member_rows.dart';
import 'package:umbra/features/policy/data/policy_providers.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../policy/support/policy_fakes.dart';
import 'support/friends_fakes.dart';
import 'support/friends_test_harness.dart';

Finder fieldWithLabel(String label) => find.byWidgetPredicate(
  (widget) => widget is TextField && widget.decoration?.labelText == label,
);

Finder buttonWith(String label) => find.widgetWithText(UmbraButton, label);

Finder dialogButton(String label) => find.descendant(
  of: find.byType(AlertDialog),
  matching: find.widgetWithText(TextButton, label),
);

void main() {
  Future<void> pumpEditor(
    WidgetTester tester, {
    required FakeFriendsApi api,
    FakeFriendsCache? cache,
    FakePolicyApi? policyApi,
    bool online = true,
    String groupId = 'g1',
  }) async {
    final rig = FriendsTestRig(api: api, cache: cache, online: online);
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: [
          ...rig.overrides,
          policyApiProvider.overrideWithValue(policyApi ?? FakePolicyApi()),
          policyCacheProvider.overrideWithValue(FakePolicyCache()),
        ],
        initialLocation: '/friends/groups/$groupId',
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();
  }

  FakeFriendsApi groupApi({
    List<FriendGroupEntity>? groups,
    Map<String, List<FriendGroupMemberEntity>>? members,
    List<FriendshipListItem>? accepted,
    bool groupDeleteConflict = false,
  }) {
    return FakeFriendsApi(
      accepted:
          accepted ??
          [
            friendshipItem(
              'f1',
              status: 'accepted',
              name: 'Ravi Menon',
              counterpartId: 'user-2',
            ),
            friendshipItem(
              'f2',
              status: 'accepted',
              name: 'Lina Park',
              counterpartId: 'user-3',
            ),
            friendshipItem(
              'f3',
              status: 'blocked',
              name: 'Jonas Weber',
              counterpartId: 'user-4',
            ),
          ],
      groups: groups ?? [friendGroup('g1', name: 'Close friends')],
      groupMembers:
          members ??
          {
            'g1': [
              friendGroupMember('g1', 'user-2'),
              friendGroupMember('g1', 'user-4'),
            ],
          },
      groupDeleteConflict: groupDeleteConflict,
    );
  }

  testWidgets('shows a skeleton while the group loads', (tester) async {
    final hold = Completer<void>();
    final rig = FriendsTestRig(api: FakeFriendsApi(hold: hold.future));
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: [
          ...rig.overrides,
          policyApiProvider.overrideWithValue(FakePolicyApi()),
          policyCacheProvider.overrideWithValue(FakePolicyCache()),
        ],
        initialLocation: '/friends/groups/g1',
      ),
      size: friendsMobileSize,
    );
    await tester.pump();

    expect(find.byType(GroupEditorScreen), findsOneWidget);
    expect(find.byType(UmbraSkeleton), findsWidgets);

    hold.complete();
    await tester.pumpAndSettle();
  });

  testWidgets('lists members with their connection states', (tester) async {
    final api = groupApi();
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text(l10n.groupEditorConnected), findsOneWidget);
    expect(find.text(l10n.groupEditorFormerFriend), findsOneWidget);
    expect(find.text('Jonas Weber'), findsNothing);
    expect(find.text(l10n.groupEditorNotConnected), findsOneWidget);
    expect(find.text(l10n.groupEditorNotConnectedNote), findsOneWidget);
    expect(find.text(l10n.groupEditorMembersCount(2)), findsOneWidget);
  });

  testWidgets('a former friend shows no name or user identifier', (
    tester,
  ) async {
    final api = groupApi(
      accepted: [
        friendshipItem(
          'f1',
          status: 'accepted',
          name: 'Ravi Menon',
          counterpartId: 'user-2',
        ),
        friendshipItem(
          'f2',
          status: 'blocked',
          name: 'Jonas Weber',
          counterpartId: 'user-4',
        ),
      ],
    );
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    final row = find.ancestor(
      of: find.text(l10n.groupEditorFormerFriend),
      matching: find.byType(GroupMemberRow),
    );

    expect(row, findsOneWidget);
    expect(
      find.descendant(of: row, matching: find.text('Jonas Weber')),
      findsNothing,
    );
    expect(
      find.descendant(of: row, matching: find.text('user-4')),
      findsNothing,
    );
    expect(
      find.descendant(
        of: row,
        matching: find.text(l10n.groupEditorNotConnected),
      ),
      findsOneWidget,
    );
    expect(
      find.descendant(
        of: row,
        matching: find.text(l10n.groupEditorNotConnectedNote),
      ),
      findsOneWidget,
    );
    expect(
      find.descendant(
        of: row,
        matching: find.byTooltip(l10n.groupEditorRemoveMember),
      ),
      findsOneWidget,
    );
  });

  testWidgets('a former friend can be removed and leaves the count', (
    tester,
  ) async {
    final api = groupApi();
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    expect(find.text(l10n.groupEditorMembersCount(2)), findsOneWidget);

    await tester.tap(find.byTooltip(l10n.groupEditorRemoveMember).last);
    await tester.pumpAndSettle();

    expect(api.removeMemberCalls, 1);
    expect(api.lastRemovedMemberId, 'user-4');
    expect(find.text(l10n.groupEditorFormerFriend), findsNothing);
    expect(find.text(l10n.groupEditorMembersCount(1)), findsOneWidget);
    expect(
      find.text(l10n.groupEditorRemoveSaved(l10n.groupEditorFormerFriend)),
      findsOneWidget,
    );
  });

  testWidgets('renames the group and confirms it', (tester) async {
    final api = groupApi();
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    await tester.enterText(
      fieldWithLabel(l10n.groupEditorNameLabel),
      'Inner circle',
    );
    await tester.pump();
    await tester.tap(buttonWith(l10n.groupEditorSaveName));
    await tester.pumpAndSettle();

    expect(api.renamedGroupNames, ['Inner circle']);
    expect(find.text(l10n.groupEditorNameSaved), findsOneWidget);
    expect(find.text('Inner circle'), findsWidgets);
  });

  testWidgets('a duplicate rename is rejected inline and names the group', (
    tester,
  ) async {
    final api = groupApi(
      groups: [
        friendGroup('g1', name: 'Close friends'),
        friendGroup('g2', name: 'Family'),
      ],
    );
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    await tester.enterText(fieldWithLabel(l10n.groupEditorNameLabel), 'family');
    await tester.pump();

    expect(find.text(l10n.friendGroupsNameDuplicate('Family')), findsOneWidget);
    final save = tester.widget<UmbraButton>(
      buttonWith(l10n.groupEditorSaveName),
    );
    expect(save.onPressed, isNull);
    expect(api.renameGroupCalls, 0);
  });

  testWidgets('adds an accepted friend from the add member sheet', (
    tester,
  ) async {
    final api = groupApi();
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    await tester.tap(buttonWith(l10n.groupEditorAddMember));
    await tester.pumpAndSettle();
    expect(find.text(l10n.groupEditorAddSheetTitle), findsOneWidget);
    expect(find.text('Lina Park'), findsOneWidget);

    await tester.tap(find.text('Lina Park'));
    await tester.pumpAndSettle();

    expect(api.addMemberCalls, 1);
    expect(api.lastAddedMemberId, 'user-3');
    expect(find.text(l10n.groupEditorAddSaved('Lina Park')), findsOneWidget);
    expect(find.text('Lina Park'), findsOneWidget);
  });

  testWidgets('removes a member from the group', (tester) async {
    final api = groupApi();
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    await tester.tap(find.byTooltip(l10n.groupEditorRemoveMember).first);
    await tester.pumpAndSettle();

    expect(api.removeMemberCalls, 1);
    expect(api.lastRemovedMemberId, 'user-2');
    expect(
      find.text(l10n.groupEditorRemoveSaved('Ravi Menon')),
      findsOneWidget,
    );
    expect(find.text('Ravi Menon'), findsNothing);
  });

  testWidgets('an empty group says its rules govern no one', (tester) async {
    final api = groupApi(
      members: {'g1': const []},
      accepted: [
        friendshipItem(
          'f1',
          status: 'accepted',
          name: 'Ravi Menon',
          counterpartId: 'user-2',
        ),
      ],
    );
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    expect(find.text(l10n.groupEditorMemberEmptyTitle), findsOneWidget);
    expect(find.text(l10n.groupEditorMemberEmptyBody), findsOneWidget);
    expect(find.text(l10n.groupEditorMembersCount(0)), findsOneWidget);
  });

  testWidgets('the add member sheet says when no friend is left', (
    tester,
  ) async {
    final api = groupApi(
      members: {
        'g1': [
          friendGroupMember('g1', 'user-2'),
          friendGroupMember('g1', 'user-3'),
        ],
      },
      accepted: [
        friendshipItem(
          'f1',
          status: 'accepted',
          name: 'Ravi Menon',
          counterpartId: 'user-2',
        ),
        friendshipItem(
          'f2',
          status: 'accepted',
          name: 'Lina Park',
          counterpartId: 'user-3',
        ),
      ],
    );
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    await tester.tap(buttonWith(l10n.groupEditorAddMember));
    await tester.pumpAndSettle();

    expect(find.text(l10n.groupEditorAddSheetEmpty), findsOneWidget);
    expect(find.text(l10n.groupEditorAddSheetDismiss), findsOneWidget);
  });

  testWidgets('delete confirmation names memberships and rules, then deletes', (
    tester,
  ) async {
    final api = groupApi();
    final policyApi = FakePolicyApi(
      rules: [
        policyRule('r1', scopeType: 'group', scopeId: 'g1'),
        policyRule('r2', scopeType: 'group', scopeId: 'g2'),
      ],
      scopes: policyScopes(groups: {'g1': 'Close friends'}),
    );
    await pumpEditor(tester, api: api, policyApi: policyApi);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    await tester.tap(buttonWith(l10n.groupEditorDelete));
    await tester.pumpAndSettle();

    expect(
      find.text(l10n.groupEditorDeleteTitle('Close friends')),
      findsOneWidget,
    );
    expect(
      find.textContaining(l10n.groupEditorDeleteMemberships(2)),
      findsOneWidget,
    );
    expect(find.textContaining(l10n.groupEditorDeleteRules(1)), findsOneWidget);

    await tester.tap(dialogButton(l10n.groupEditorDeleteConfirm));
    await tester.pumpAndSettle();

    expect(api.deleteGroupCalls, 1);
    expect(api.lastDeletedGroupId, 'g1');
    expect(find.byType(FriendGroupsScreen), findsOneWidget);
    expect(find.text(l10n.friendGroupsEmptyTitle), findsOneWidget);
  });

  testWidgets('a rule that still scopes to the group keeps the dialog open', (
    tester,
  ) async {
    final api = groupApi(groupDeleteConflict: true);
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    await tester.tap(buttonWith(l10n.groupEditorDelete));
    await tester.pumpAndSettle();
    await tester.tap(dialogButton(l10n.groupEditorDeleteConfirm));
    await tester.pumpAndSettle();

    expect(find.byType(AlertDialog), findsOneWidget);
    expect(find.text(l10n.groupEditorDeleteConflict), findsOneWidget);
    expect(find.byType(GroupEditorScreen), findsOneWidget);
  });

  testWidgets('offline reads the cached group and pauses editing', (
    tester,
  ) async {
    final api = groupApi();
    final cache =
        FakeFriendsCache(
            groups: FriendGroupPage(
              items: [friendGroup('g1', name: 'Close friends')],
              nextCursor: null,
            ),
            accepted: FriendshipPage(
              items: [
                friendshipItem(
                  'f1',
                  status: 'accepted',
                  name: 'Ravi Menon',
                  counterpartId: 'user-2',
                ),
              ],
              nextCursor: null,
            ),
          )
          ..groupMembers['g1'] = FriendGroupMemberPage(
            items: [friendGroupMember('g1', 'user-2')],
            nextCursor: null,
          );

    await pumpEditor(tester, api: api, cache: cache, online: false);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    expect(find.text(l10n.groupEditorOffline), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    final save = tester.widget<UmbraButton>(
      buttonWith(l10n.groupEditorSaveName),
    );
    expect(save.onPressed, isNull);
    expect(api.groupCalls, 0);
    expect(api.groupMemberCalls, 0);
  });

  testWidgets('a failed load offers an inline retry', (tester) async {
    final api = FakeFriendsApi(groupsError: true);
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    expect(find.text(l10n.groupEditorLoadError), findsOneWidget);
    expect(find.text(l10n.retryLabel), findsOneWidget);
  });

  testWidgets('a group that no longer exists points back to the list', (
    tester,
  ) async {
    final api = groupApi(groups: [friendGroup('g2', name: 'Other')]);
    await pumpEditor(tester, api: api);

    final l10n = AppLocalizations.of(
      tester.element(find.byType(GroupEditorScreen)),
    );
    expect(find.text(l10n.groupEditorMissingTitle), findsOneWidget);
    expect(find.text(l10n.groupEditorBackGroups), findsOneWidget);
  });
}
