import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/friends/data/friends_providers.dart';
import 'package:umbra/features/friends/friends_routes.dart';
import 'package:umbra/features/friends/presentation/friend_requests_screen.dart';
import 'package:umbra/features/friends/presentation/friends_screen.dart';
import 'package:umbra/features/friends/presentation/invite_friend_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../../core/support/fakes.dart';
import 'friends_fakes.dart';

/// Boots Screens 9-11 on a small test router with the real screen widgets and
/// fakes injected through Riverpod.
///
/// A screen test never reaches the network or the preferences plugin, and the
/// fixed clock keeps the invitation expiry deterministic.
Future<GoRouter> pumpFriends(
  WidgetTester tester, {
  String location = FriendsRoutes.friends,
  required FakeFriendsApi api,
  FakeFriendsCache? cache,
  ConnectivityStatus status = ConnectivityStatus.online,
  DateTime? now,
  Size size = const Size(390, 844),
  Brightness brightness = Brightness.light,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);

  final router = GoRouter(
    initialLocation: location,
    routes: [
      GoRoute(
        path: FriendsRoutes.friends,
        builder: (context, state) => const Scaffold(body: FriendsScreen()),
      ),
      GoRoute(
        path: FriendsRoutes.requests,
        builder: (context, state) => const FriendRequestsScreen(),
      ),
      GoRoute(
        path: FriendsRoutes.invite,
        builder: (context, state) => const InviteFriendScreen(),
      ),
    ],
  );
  addTearDown(router.dispose);

  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        sessionStateProvider.overrideWithValue(
          AsyncData(SignedIn(testUser(displayName: 'Dana Whitfield'))),
        ),
        connectivityStatusProvider.overrideWithValue(AsyncData(status)),
        friendsApiProvider.overrideWithValue(api),
        friendsCacheProvider.overrideWithValue(cache ?? FakeFriendsCache()),
        friendsNowProvider.overrideWithValue(now ?? friendsTestNow),
        inviteLinkBaseProvider.overrideWithValue('https://umbra.test/invite'),
      ],
      child: MaterialApp.router(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        theme: brightness == Brightness.dark
            ? UmbraTheme.dark(umbraDeviceClassForWidth(size.width))
            : UmbraTheme.light(umbraDeviceClassForWidth(size.width)),
        routerConfig: router,
      ),
    ),
  );
  await tester.pumpAndSettle();
  return router;
}
