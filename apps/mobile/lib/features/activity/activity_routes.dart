/// The Screen 15 and 16 destinations (FEAT-008).
///
/// The log is the Activity shell tab; the detail is a nested route under it so
/// the tab stays selected and the detail keeps its own back action.
abstract final class ActivityRoutes {
  static const log = '/activity';
  static String detail(String actionId) =>
      '$log/${Uri.encodeComponent(actionId)}';

  static const logName = 'activity';
  static const detailName = 'action-detail';
}
