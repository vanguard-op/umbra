import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/features/friends/data/friends_models.dart';
import 'package:umbra/features/friends/friends_routes.dart';
import 'package:umbra/features/friends/presentation/friend_requests_screen.dart';

import 'support/friends_fakes.dart';
import 'support/friends_harness.dart';

void main() {
  const tall = Size(390, 4000);

  testWidgets(
    'one-time consent starts selected and the accept action names it',
    (tester) async {
      await pumpFriends(
        tester,
        size: tall,
        location: FriendsRoutes.requests,
        api: FakeFriendsApi(
          pending: [
            friendshipItem('request-1', name: 'Ravi Menon'),
            friendshipItem(
              'request-out',
              requesterId: 'user-1',
              addresseeId: 'user-2',
              name: 'Mira Chen',
            ),
          ],
        ),
      );

      expect(find.byType(FriendRequestsScreen), findsOneWidget);
      expect(find.text('Ravi Menon wants to connect.'), findsOneWidget);
      expect(find.text('Accept with one conversation'), findsOneWidget);
      final oneTime = tester.widget<RadioListTile<String>>(
        find.byWidgetPredicate(
          (widget) =>
              widget is RadioListTile<String> && widget.value == 'one_time',
        ),
      );
      expect(oneTime.selected, isTrue);
      expect(find.text('Waiting for Mira Chen.'), findsOneWidget);
      expect(find.text('Waiting'), findsOneWidget);
    },
  );

  testWidgets('accept sends the chosen one-time scope and opens Friends', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      pending: [friendshipItem('request-1', name: 'Ravi Menon')],
    );
    await pumpFriends(
      tester,
      location: FriendsRoutes.requests,
      api: api,
      size: tall,
    );

    await tester.tap(find.text('Accept with one conversation'));
    await tester.pumpAndSettle();

    expect(api.decisions, hasLength(1));
    expect(api.decisions.single.friendshipId, 'request-1');
    expect(api.decisions.single.status, 'accepted');
    expect(api.decisions.single.shadowConsent, 'one_time');
    expect(find.text('Your friends'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('changing the scope changes the accept payload and label', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      pending: [friendshipItem('request-1', name: 'Ravi Menon')],
    );
    await pumpFriends(
      tester,
      location: FriendsRoutes.requests,
      api: api,
      size: tall,
    );

    await tester.tap(find.text('Until I withdraw'));
    await tester.pumpAndSettle();
    expect(find.text('Accept with ongoing contact'), findsOneWidget);

    await tester.tap(find.text('Accept with ongoing contact'));
    await tester.pumpAndSettle();

    expect(api.decisions.single.shadowConsent, 'persistent');
  });

  testWidgets('decline closes the request without a reason', (tester) async {
    final api = FakeFriendsApi(
      pending: [friendshipItem('request-1', name: 'Ravi Menon')],
    );
    await pumpFriends(
      tester,
      location: FriendsRoutes.requests,
      api: api,
      size: tall,
    );

    await tester.tap(find.text('Decline'));
    await tester.pumpAndSettle();

    expect(api.decisions.single.status, 'declined');
    expect(api.decisions.single.shadowConsent, isNull);
    expect(find.text("Ravi Menon's request is closed."), findsOneWidget);
    expect(find.text('Ravi Menon wants to connect.'), findsNothing);
  });

  testWidgets('the consent details sheet explains the scope', (tester) async {
    await pumpFriends(
      tester,
      size: tall,
      location: FriendsRoutes.requests,
      api: FakeFriendsApi(
        pending: [friendshipItem('request-1', name: 'Ravi Menon')],
      ),
    );

    await tester.tap(find.text('What this allows'));
    await tester.pumpAndSettle();

    expect(find.text('What shadow contact allows'), findsOneWidget);
    expect(
      find.text('Times that work for you, and plans you might join.'),
      findsOneWidget,
    );
    expect(
      find.text(
        'It will not speak as you, share your memories, or reach anyone else. Every message it sends is labelled as an agent acting for your friend.',
      ),
      findsOneWidget,
    );

    await tester.tap(find.text('Close'));
    await tester.pumpAndSettle();
    expect(find.text('What shadow contact allows'), findsNothing);
  });

  testWidgets(
    'no pending request shows a calm empty state with a Friends link',
    (tester) async {
      await pumpFriends(
        tester,
        size: tall,
        location: FriendsRoutes.requests,
        api: FakeFriendsApi(),
      );

      expect(find.text('No requests waiting.'), findsOneWidget);
      expect(
        find.text('When someone asks to connect, their request appears here.'),
        findsOneWidget,
      );
      expect(find.text('Back to friends'), findsWidgets);
    },
  );

  testWidgets('a failed request read stays inline beside a cached request', (
    tester,
  ) async {
    final cache = FakeFriendsCache(
      pending: FriendshipPage(
        items: [friendshipItem('request-1', name: 'Ravi Menon')],
        nextCursor: null,
      ),
    );

    await pumpFriends(
      tester,
      size: tall,
      location: FriendsRoutes.requests,
      api: FakeFriendsApi(pendingError: true),
      cache: cache,
    );

    expect(
      find.text(
        'Requests could not load. Check your connection and try again.',
      ),
      findsOneWidget,
    );
    expect(find.text('Ravi Menon wants to connect.'), findsOneWidget);
  });

  testWidgets('offline keeps the cached request but disables the decision', (
    tester,
  ) async {
    final api = FakeFriendsApi();
    final cache = FakeFriendsCache(
      pending: FriendshipPage(
        items: [friendshipItem('request-1', name: 'Ravi Menon')],
        nextCursor: null,
      ),
    );

    await pumpFriends(
      tester,
      size: tall,
      location: FriendsRoutes.requests,
      api: api,
      cache: cache,
      status: ConnectivityStatus.offline,
    );

    expect(
      find.text(
        'You\'re offline. Showing the last request you loaded. You can decide when you reconnect.',
      ),
      findsOneWidget,
    );
    final accept = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Accept with one conversation'),
    );
    expect(accept.onPressed, isNull);
    expect(api.pendingCalls, 0);
  });

  testWidgets('loading shows a skeleton request card', (tester) async {
    final hold = Completer<void>();
    await pumpFriends(
      tester,
      size: tall,
      location: FriendsRoutes.requests,
      api: FakeFriendsApi(hold: hold.future),
    );

    expect(find.bySemanticsLabel('Loading friend requests'), findsOneWidget);
    expect(find.text('No requests waiting.'), findsNothing);

    hold.complete();
    await tester.pumpAndSettle();
    expect(find.text('No requests waiting.'), findsOneWidget);
  });

  testWidgets('the tablet layout keeps the decision card usable', (
    tester,
  ) async {
    await pumpFriends(
      tester,
      location: FriendsRoutes.requests,
      api: FakeFriendsApi(
        pending: [friendshipItem('request-1', name: 'Ravi Menon')],
      ),
      size: const Size(800, 4000),
    );

    expect(find.text('Accept with one conversation'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
