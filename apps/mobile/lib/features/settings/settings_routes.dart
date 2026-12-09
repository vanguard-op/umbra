/// The Screen 18 destination and the settings paths it opens
/// (FEAT-005, FEAT-012, FEAT-002, FEAT-015).
///
/// Settings is a root drill-down from Home, not a shell tab, so its app bar owns
/// the back action.
abstract final class SettingsRoutes {
  static const settings = '/settings';
  static const name = 'settings';
  static const policy = '/settings/policy';
  static const memory = '/settings/memory';
  static const privacy = '/settings/privacy';
  static const privacyName = 'privacy-and-data';
}
