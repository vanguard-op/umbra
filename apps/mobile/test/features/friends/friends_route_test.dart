import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/app.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/features/friends/data/friends_providers.dart';
import 'package:umbra/features/home/data/home_providers.dart';

import '../../core/support/fakes.dart';
import '../home/support/home_fakes.dart';
import 'support/friends_fakes.dart';

/// Boots the signed-in app and opens Screens 9-11 through the shell, proving
/// the route and the composition the feature module contributes.
void main() {
  testWidgets(
    'opens Friends, Invite Friend, and Friend Requests in the shell',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      final friends = FakeFriendsApi(
        accepted: [
          friendshipItem(
            'friendship-1',
            status: 'accepted',
            consent: 'persistent',
            name: 'Ravi Menon',
          ),
        ],
        invites: [inviteEntity('invite-1', email: 'ravi@example.com')],
      );

      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            sessionStateProvider.overrideWithValue(
              AsyncData(SignedIn(testUser(displayName: 'Dana Whitfield'))),
            ),
            connectivityStatusProvider.overrideWithValue(
              const AsyncData(ConnectivityStatus.online),
            ),
            homeApiProvider.overrideWithValue(FakeHomeApi()),
            homeCacheProvider.overrideWithValue(FakeHomeCache()),
            homeNowProvider.overrideWithValue(friendsTestNow),
            friendsApiProvider.overrideWithValue(friends),
            friendsCacheProvider.overrideWithValue(FakeFriendsCache()),
            friendsNowProvider.overrideWithValue(friendsTestNow),
            inviteLinkBaseProvider.overrideWithValue(
              'https://umbra.test/invite',
            ),
            telemetryClientProvider.overrideWithValue(
              RecordingTelemetryClient(),
            ),
          ],
          child: const UmbraApp(),
        ),
      );
      await tester.pumpAndSettle();

      await tester.tap(find.text('Friends'));
      await tester.pumpAndSettle();

      expect(find.text('Your friends'), findsOneWidget);
      expect(find.text('Ravi Menon'), findsOneWidget);
      expect(find.text('Persistent consent'), findsOneWidget);

      await tester.tap(find.widgetWithText(OutlinedButton, 'Invite a friend'));
      await tester.pumpAndSettle();

      expect(find.text('Your invite link'), findsOneWidget);

      await tester.tap(find.byTooltip('Back to friends'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Review requests'));
      await tester.pumpAndSettle();

      expect(find.text('Friend requests'), findsWidgets);
      expect(find.text('No requests waiting.'), findsOneWidget);
      // The drill-downs stay inside the signed-in shell.
      expect(find.text('Home'), findsOneWidget);
    },
  );
}
