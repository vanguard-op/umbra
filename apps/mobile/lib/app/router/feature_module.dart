import 'package:flutter/widgets.dart';
import 'package:go_router/go_router.dart';

/// The four destinations of the signed-in shell (Screen 6 bottom navigation).
enum AppShellTab {
  home(path: '/home', routeName: 'home'),
  conversations(path: '/threads', routeName: 'conversations'),
  friends(path: '/friends', routeName: 'friends'),
  activity(path: '/activity', routeName: 'activity');

  const AppShellTab({required this.path, required this.routeName});

  final String path;
  final String routeName;
}

/// The registration seam a feature task uses to add its screens without
/// editing the core router.
///
/// A feature folder exposes one `const featureModule` in
/// `lib/features/<feature>/feature.dart`. The generator in
/// `lib/app/router/feature_manifest_generator.dart` composes every module into
/// `feature_manifest.g.dart`, and the core router adds:
///
/// - [rootRoutes] at the top level (drill-downs such as a thread or settings);
/// - [tabScreens] as the body of a shell branch, replacing the tab's default
///   empty state;
/// - [tabRoutes] as nested routes under that branch (paths are relative to the
///   tab path).
class FeatureModule {
  const FeatureModule({
    required this.id,
    this.rootRoutes = const [],
    this.tabScreens = const {},
    this.tabRoutes = const {},
  });

  final String id;
  final List<RouteBase> rootRoutes;
  final Map<AppShellTab, WidgetBuilder> tabScreens;
  final Map<AppShellTab, List<RouteBase>> tabRoutes;
}
