import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/app.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/friends/data/friends_providers.dart';
import 'package:umbra/features/home/data/home_providers.dart';

import '../../features/friends/support/friends_fakes.dart';
import '../../features/home/support/home_fakes.dart';
import '../support/fakes.dart';

void main() {
  Future<void> pumpApp(
    WidgetTester tester, {
    required SessionState session,
    Size size = const Size(390, 844),
  }) async {
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          sessionStateProvider.overrideWithValue(AsyncData(session)),
          connectivityStatusProvider.overrideWithValue(
            const AsyncData(ConnectivityStatus.online),
          ),
          homeApiProvider.overrideWithValue(FakeHomeApi()),
          homeCacheProvider.overrideWithValue(FakeHomeCache()),
          friendsApiProvider.overrideWithValue(FakeFriendsApi()),
          friendsCacheProvider.overrideWithValue(FakeFriendsCache()),
        ],
        child: const UmbraApp(),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets(
    'mobile shell exposes the four tabs and the Activity empty state',
    (tester) async {
      await pumpApp(tester, session: SignedIn(testUser()));

      expect(find.byType(NavigationBar), findsOneWidget);
      expect(find.text('Home'), findsOneWidget);
      expect(find.text('Conversations'), findsOneWidget);
      expect(find.text('Friends'), findsOneWidget);
      expect(find.text('Activity'), findsOneWidget);

      await tester.tap(find.text('Activity'));
      await tester.pumpAndSettle();

      expect(find.text('Nothing has been acted on yet.'), findsOneWidget);
      expect(find.text('Back to Home'), findsOneWidget);
    },
  );

  testWidgets('Home, Conversations, and Friends render their empty states', (
    tester,
  ) async {
    await pumpApp(tester, session: SignedIn(testUser()));

    expect(find.text('Nothing needs you yet.'), findsOneWidget);

    await tester.tap(find.text('Conversations'));
    await tester.pumpAndSettle();
    expect(find.text('No conversations yet.'), findsOneWidget);

    await tester.tap(find.text('Friends'));
    await tester.pumpAndSettle();
    expect(find.text('No friends yet.'), findsOneWidget);
  });

  testWidgets('tablet and desktop use the side rail', (tester) async {
    await pumpApp(
      tester,
      session: SignedIn(testUser()),
      size: const Size(900, 1200),
    );

    expect(find.byType(NavigationRail), findsOneWidget);
    expect(find.byType(NavigationBar), findsNothing);
  });

  testWidgets('signed-out visitors see the entry point, not the shell', (
    tester,
  ) async {
    await pumpApp(tester, session: const SignedOut());

    expect(find.text('Umbra'), findsOneWidget);
    expect(find.text('Your shadow, in the room.'), findsOneWidget);
    expect(find.text('Create account'), findsOneWidget);
    expect(find.byType(NavigationBar), findsNothing);
  });

  testWidgets('an unattested account is held at Age Attestation', (
    tester,
  ) async {
    await pumpApp(
      tester,
      session: SignedIn(testUser(ageAttestedAt: null, status: 'pending')),
    );

    expect(find.byType(NavigationBar), findsNothing);
    expect(find.text('Finish activating your account.'), findsOneWidget);
    expect(find.text('Confirm my age'), findsOneWidget);
    expect(find.text('Umbra'), findsNothing);
  });
}
