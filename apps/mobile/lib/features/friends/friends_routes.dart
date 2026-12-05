/// The in-shell destinations Screens 9-11 own.
///
/// The core router gives the Friends tab its path; the two drill-downs live
/// under that branch so the shell and its bottom navigation stay in place.
abstract final class FriendsRoutes {
  static const friends = '/friends';
  static const requests = '/friends/requests';
  static const invite = '/friends/invite';

  static const requestsName = 'friend-requests';
  static const inviteName = 'invite-friend';
}
