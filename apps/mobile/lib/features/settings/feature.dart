import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import 'presentation/settings_screen.dart';
import 'settings_routes.dart';

/// Screen 18, Phase 1 slice: Settings (FEAT-001, FEAT-005, FEAT-012).
///
/// A root drill-down from Home. Policy and Shadow memory are separate root
/// routes beneath the same path, so each screen owns its app bar and back
/// action.
final featureModule = FeatureModule(
  id: 'settings',
  rootRoutes: [
    GoRoute(
      path: SettingsRoutes.settings,
      name: SettingsRoutes.name,
      builder: (context, state) => const SettingsScreen(),
    ),
  ],
);
