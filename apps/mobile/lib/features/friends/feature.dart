import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import 'friends_routes.dart';
import 'presentation/friend_groups_screen.dart';
import 'presentation/friend_requests_screen.dart';
import 'presentation/friends_screen.dart';
import 'presentation/group_editor_screen.dart';
import 'presentation/invite_friend_screen.dart';

/// Screens 9-11 and 25-26: the Friends tab, Friend Requests, Invite Friend,
/// Friend Groups, and the Group Editor (FEAT-003, FEAT-005, Flows 2 and 10).
///
/// The drill-downs are nested under the Friends branch so the signed-in shell
/// and its bottom navigation stay in place while the owner drills down.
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
      GoRoute(
        path: 'groups',
        name: FriendsRoutes.groupsName,
        builder: (context, state) => const FriendGroupsScreen(),
        routes: [
          GoRoute(
            path: ':groupId',
            name: FriendsRoutes.groupName,
            builder: (context, state) => GroupEditorScreen(
              groupId: state.pathParameters['groupId'] ?? '',
            ),
          ),
        ],
      ),
    ],
  },
);
