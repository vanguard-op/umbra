import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import 'friends_routes.dart';
import 'presentation/friend_requests_screen.dart';
import 'presentation/friends_screen.dart';
import 'presentation/invite_friend_screen.dart';

/// Screens 9-11: the Friends tab, Friend Requests, and Invite Friend
/// (FEAT-003, Flow 2).
///
/// Requests and Invite are nested under the Friends branch so the signed-in
/// shell and its bottom navigation stay in place while the owner drills down.
final featureModule = FeatureModule(
  id: 'friends',
  tabScreens: {AppShellTab.friends: (context) => const FriendsScreen()},
  tabRoutes: {
    AppShellTab.friends: [
      GoRoute(
        path: 'requests',
        name: FriendsRoutes.requestsName,
        builder: (context, state) => const FriendRequestsScreen(),
      ),
      GoRoute(
        path: 'invite',
        name: FriendsRoutes.inviteName,
        builder: (context, state) => const InviteFriendScreen(),
      ),
    ],
  },
);
