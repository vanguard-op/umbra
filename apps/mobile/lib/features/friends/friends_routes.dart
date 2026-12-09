/// The in-shell destinations Screens 9, 10, 11, 25, and 26 own.
///
/// The core router gives the Friends tab its path; the drill-downs live under
/// that branch so the shell and its bottom navigation stay in place.
abstract final class FriendsRoutes {
  static const friends = '/friends';
  static const requests = '/friends/requests';
  static const invite = '/friends/invite';
  static const groups = '/friends/groups';

  static String group(String id) => '$groups/${Uri.encodeComponent(id)}';

  static const requestsName = 'friend-requests';
  static const inviteName = 'invite-friend';
  static const groupsName = 'friend-groups';
  static const groupName = 'friend-group-editor';
}
