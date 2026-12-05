import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import 'memory_routes.dart';
import 'presentation/shadow_memory_screen.dart';

/// Screen 17: Shadow Memory (FEAT-002).
///
/// A root drill-down under Settings, so the app bar owns the back action
/// instead of the signed-in tab shell.
final featureModule = FeatureModule(
  id: 'memory',
  rootRoutes: [
    GoRoute(
      path: MemoryRoutes.memory,
      name: MemoryRoutes.name,
      builder: (context, state) => const ShadowMemoryScreen(),
    ),
  ],
);
