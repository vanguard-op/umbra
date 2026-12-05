import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/features/friends/data/friends_format.dart';
import 'package:umbra/features/friends/data/friends_models.dart';
import 'package:umbra/features/friends/friends_routes.dart';
import 'package:umbra/features/friends/presentation/invite_friend_screen.dart';

import 'support/friends_fakes.dart';
import 'support/friends_harness.dart';

void main() {
  const tall = Size(390, 5000);

  testWidgets('no invite yet explains the link and disables Copy', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: FakeFriendsApi(),
      size: tall,
    );

    expect(find.byType(InviteFriendScreen), findsOneWidget);
    expect(find.text('Your invite link'), findsOneWidget);
    expect(
      find.text(
        'Create a single-use link, then copy or share it. It works once and expires after seven days.',
      ),
      findsOneWidget,
    );
    final copy = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Copy link'),
    );
    expect(copy.onPressed, isNull);
    expect(find.text('Create invite link'), findsOneWidget);
  });

  testWidgets('creating a link shows the single-use URL and copies it', (
    tester,
  ) async {
    final clipboard = <MethodCall>[];
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(SystemChannels.platform, (call) async {
          if (call.method == 'Clipboard.setData') {
            clipboard.add(call);
          }
          return null;
        });
    addTearDown(() {
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(SystemChannels.platform, null);
    });

    final api = FakeFriendsApi();
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: api,
      size: tall,
    );

    await tester.tap(find.text('Create invite link'));
    await tester.pumpAndSettle();

    expect(api.createCalls, 1);
    expect(
      find.textContaining('https://umbra.test/invite/token-1'),
      findsOneWidget,
    );
    expect(find.text('Share'), findsOneWidget);

    await tester.tap(find.widgetWithText(FilledButton, 'Copy link'));
    await tester.pumpAndSettle();

    expect(clipboard, hasLength(1));
    expect(find.text('Link copied.'), findsOneWidget);
  });

  testWidgets('the share sheet opens with a copy fallback and closes', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: FakeFriendsApi(),
      size: tall,
    );

    await tester.tap(find.text('Create invite link'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Share'));
    await tester.pumpAndSettle();

    expect(find.text('Share invite'), findsOneWidget);
    expect(
      find.text(
        'Anyone with this link can connect with you once. It stops working after the connection or after seven days.',
      ),
      findsOneWidget,
    );
    expect(find.text('Share to another app'), findsOneWidget);

    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();
    expect(find.text('Share invite'), findsNothing);
  });

  testWidgets('link creation failure stays inline with a retry', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: FakeFriendsApi(createError: FriendActionFailure.offline),
      size: tall,
    );

    await tester.tap(find.text('Create invite link'));
    await tester.pumpAndSettle();

    expect(
      find.text('You\'re offline. Try again when you reconnect.'),
      findsOneWidget,
    );
    expect(find.text('Try again'), findsOneWidget);
    expect(find.text('Create invite link'), findsOneWidget);
  });

  testWidgets('an expired link shows the expired state and regenerate action', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: FakeFriendsApi(
        createdInvite: inviteEntity(
          'invite-expired',
          expiresAt: friendsTestNow.subtract(const Duration(hours: 1)),
        ),
      ),
      size: tall,
    );

    await tester.tap(find.text('Create invite link'));
    await tester.pumpAndSettle();

    expect(
      find.text('This link expired. Create a new one when you are ready.'),
      findsOneWidget,
    );
    expect(find.text('Create a new link'), findsOneWidget);
    final copy = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Copy link'),
    );
    expect(copy.onPressed, isNull);
  });

  testWidgets('an invalid email is marked before any request is sent', (
    tester,
  ) async {
    final api = FakeFriendsApi();
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: api,
      size: tall,
    );

    await tester.enterText(find.byType(TextField), 'not-an-email');
    await tester.tap(find.text('Send email invite'));
    await tester.pumpAndSettle();

    expect(find.text('Enter a valid email address.'), findsOneWidget);
    expect(api.createCalls, 0);
  });

  testWidgets('a valid email sends the invitation and confirms the address', (
    tester,
  ) async {
    final api = FakeFriendsApi();
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: api,
      size: tall,
    );

    await tester.enterText(find.byType(TextField), 'friend@example.com');
    await tester.tap(find.text('Send email invite'));
    await tester.pumpAndSettle();

    expect(api.createCalls, 1);
    expect(api.invitedEmails.single, 'friend@example.com');
    expect(find.text('Invitation sent to friend@example.com.'), findsOneWidget);
  });

  testWidgets('recent invitations show their status and expiry', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: FakeFriendsApi(
        invites: [
          inviteEntity('invite-1', email: 'ravi@example.com'),
          inviteEntity(
            'invite-2',
            status: 'expired',
            expiresAt: friendsTestNow.subtract(const Duration(days: 1)),
          ),
          inviteEntity('invite-3', status: 'resolved'),
        ],
      ),
      size: tall,
    );

    expect(find.text('Recent invitations'), findsOneWidget);
    expect(find.text('ravi@example.com'), findsOneWidget);
    expect(find.text('Link invitation'), findsNWidgets(2));
    expect(find.text('Waiting'), findsOneWidget);
    expect(find.text('Expired'), findsOneWidget);
    expect(find.text('Accepted'), findsOneWidget);
    expect(find.textContaining('Expires '), findsOneWidget);
    expect(find.textContaining('Expired '), findsOneWidget);
  });

  testWidgets('offline keeps the recent list and disables every write', (
    tester,
  ) async {
    final api = FakeFriendsApi();
    final cache = FakeFriendsCache(
      invites: InvitePage(
        items: [inviteEntity('invite-1', email: 'ravi@example.com')],
        nextCursor: null,
      ),
    );

    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: api,
      cache: cache,
      status: ConnectivityStatus.offline,
      size: tall,
    );

    expect(
      find.text(
        'Invitations need a connection. You can still copy a link you already created.',
      ),
      findsOneWidget,
    );
    final create = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Create invite link'),
    );
    expect(create.onPressed, isNull);
    final email = tester.widget<OutlinedButton>(
      find.widgetWithText(OutlinedButton, 'Send email invite'),
    );
    expect(email.onPressed, isNull);
    expect(find.text('ravi@example.com'), findsOneWidget);
    expect(api.inviteCalls, 0);
  });

  testWidgets('a failed recent read stays inline above cached invitations', (
    tester,
  ) async {
    final cache = FakeFriendsCache(
      invites: InvitePage(
        items: [inviteEntity('invite-1', email: 'ravi@example.com')],
        nextCursor: null,
      ),
    );

    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: FakeFriendsApi(invitesError: true),
      cache: cache,
      size: tall,
    );

    expect(
      find.text(
        'Recent invitations could not load. Check your connection and try again.',
      ),
      findsOneWidget,
    );
    expect(find.text('ravi@example.com'), findsOneWidget);
  });

  testWidgets('loading shows the link card skeleton', (tester) async {
    final hold = Completer<void>();
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: FakeFriendsApi(hold: hold.future),
      size: tall,
    );

    expect(find.bySemanticsLabel('Loading invitations'), findsOneWidget);
    expect(find.text('Your invite link'), findsNothing);

    hold.complete();
    await tester.pumpAndSettle();
    expect(find.text('Your invite link'), findsOneWidget);
  });

  testWidgets('the tablet layout keeps the link and email usable', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      location: FriendsRoutes.invite,
      api: FakeFriendsApi(),
      size: const Size(800, 1300),
    );

    expect(find.text('Your invite link'), findsOneWidget);
    expect(find.text('Or send it by email'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
