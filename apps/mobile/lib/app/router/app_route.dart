/// The app's navigation destinations.
///
/// A destination's [path] is the URL it owns and [name] is the stable handle
/// the router and callers use instead of repeating a path.
enum AppRoute {
  home(path: '/', name: 'home');

  const AppRoute({required this.path, required this.name});

  final String path;
  final String name;
}
