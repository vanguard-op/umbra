/// The Screen 14 destination (FEAT-006).
///
/// Connections is a root drill-down under Settings, so the screen owns its app
/// bar and back action instead of sitting inside the tab shell.
abstract final class ConnectionsRoutes {
  static const connections = '/settings/connections';
  static const name = 'connections';
}
