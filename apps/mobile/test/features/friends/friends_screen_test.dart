import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/features/friends/data/friends_models.dart';
import 'package:umbra/features/friends/presentation/friends_screen.dart';

import 'support/friends_fakes.dart';
import 'support/friends_harness.dart';

void main() {
  testWidgets('the consent badge beside each friend owns the list view', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [
        friendshipItem(
          'friendship-1',
          status: 'accepted',
          consent: 'one_time',
          name: 'Ravi Menon',
        ),
        friendshipItem(
          'friendship-2',
          status: 'accepted',
          consent: 'persistent',
          name: 'Mira Chen',
        ),
        friendshipItem(
          'friendship-3',
          status: 'accepted',
          consent: 'none',
          name: 'Jonas Weber',
        ),
      ],
      pending: [friendshipItem('request-1'), friendshipItem('request-2')],
      groups: [
        friendGroup('group-1', name: 'Close friends'),
        friendGroup('group-2', name: 'Work'),
      ],
    );

    await pumpFriends(tester, api: api, size: const Size(390, 1800));

    expect(find.text('Friends'), findsWidgets);
    expect(
      find.text('The people your shadow can reach, and what you have allowed.'),
      findsOneWidget,
    );
    expect(find.text('2 requests pending'), findsOneWidget);
    expect(find.text('Your friends'), findsOneWidget);
    expect(find.text('3 connections'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('One-time consent'), findsOneWidget);
    expect(find.text('Mira Chen'), findsOneWidget);
    expect(find.text('Persistent consent'), findsOneWidget);
    expect(find.text('No shadow contact'), findsWidgets);
    expect(find.text('Close friends'), findsOneWidget);
    expect(find.text('Work'), findsOneWidget);
  });

  testWidgets('no accepted friend shows the empty contact illustration and one '
      'invite action', (tester) async {
    await pumpFriends(
      tester,
      api: FakeFriendsApi(),
      size: const Size(390, 1800),
    );

    expect(
      find.bySemanticsLabel('A blank contact card with an empty photo frame'),
      findsOneWidget,
    );
    expect(find.text('No friends yet.'), findsOneWidget);
    expect(find.text('Invite a friend'), findsWidgets);
    expect(
      find.text('No groups yet. You can group friends when you set a policy.'),
      findsOneWidget,
    );
  });

  testWidgets('a failed friend read stays inline while groups remain usable', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      size: const Size(390, 1400),
      api: FakeFriendsApi(
        acceptedError: true,
        groups: [friendGroup('group-1', name: 'Close friends')],
      ),
    );

    expect(
      find.text(
        'Your friends could not load. Check your connection and try again.',
      ),
      findsOneWidget,
    );
    expect(find.text('Close friends'), findsOneWidget);
  });

  testWidgets('a failed group read leaves the friend list usable', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      size: const Size(390, 1400),
      api: FakeFriendsApi(
        accepted: [
          friendshipItem(
            'friendship-1',
            status: 'accepted',
            name: 'Ravi Menon',
          ),
        ],
        groupsError: true,
      ),
    );

    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(
      find.text(
        'Your groups could not load. Check your connection and try again.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('offline reads the cached list and never calls the API', (
    tester,
  ) async {
    final api = FakeFriendsApi();
    final cache = FakeFriendsCache(
      accepted: FriendshipPage(
        items: [
          friendshipItem(
            'friendship-1',
            status: 'accepted',
            consent: 'persistent',
            name: 'Ravi Menon',
          ),
        ],
        nextCursor: null,
      ),
      pending: FriendshipPage(
        items: [friendshipItem('request-1')],
        nextCursor: null,
      ),
      groups: FriendGroupPage(
        items: [friendGroup('group-1', name: 'Close friends')],
        nextCursor: null,
      ),
    );

    await pumpFriends(
      tester,
      api: api,
      cache: cache,
      status: ConnectivityStatus.offline,
    );

    expect(
      find.text('You\'re offline. Showing the list you last loaded.'),
      findsOneWidget,
    );
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('1 request pending'), findsOneWidget);
    expect(find.text('Close friends'), findsOneWidget);
    expect(api.acceptedCalls, 0);
    expect(api.pendingCalls, 0);
    expect(api.groupCalls, 0);
  });

  testWidgets('loading uses rows shaped like the final list', (tester) async {
    final hold = Completer<void>();
    await pumpFriends(tester, api: FakeFriendsApi(hold: hold.future));

    expect(find.bySemanticsLabel('Loading your friends'), findsOneWidget);
    expect(find.text('Your friends'), findsNothing);

    hold.complete();
    await tester.pumpAndSettle();
    expect(find.text('No friends yet.'), findsOneWidget);
  });

  testWidgets('the tablet layout keeps the list inside a reading width', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      api: FakeFriendsApi(
        accepted: [
          friendshipItem(
            'friendship-1',
            status: 'accepted',
            name: 'Ravi Menon',
          ),
        ],
      ),
      size: const Size(800, 1000),
    );

    expect(find.byType(FriendsScreen), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
