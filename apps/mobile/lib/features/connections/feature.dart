import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import 'connections_routes.dart';
import 'presentation/connections_screen.dart';

/// Screen 14: Connections (FEAT-006).
///
/// A root drill-down from Settings; the provider cards own the screen and the
/// consent URL opens outside the app.
final featureModule = FeatureModule(
  id: 'connections',
  rootRoutes: [
    GoRoute(
      path: ConnectionsRoutes.connections,
      name: ConnectionsRoutes.name,
      builder: (context, state) => const ConnectionsScreen(),
    ),
  ],
);
