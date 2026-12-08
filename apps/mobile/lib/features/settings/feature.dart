import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import 'presentation/privacy_screen.dart';
import 'presentation/settings_screen.dart';
import 'settings_routes.dart';

/// Screens 18 and 24: Settings and Privacy and Data (FEAT-001, FEAT-005,
/// FEAT-012, FEAT-015).
///
/// A root drill-down from Home. Policy, Shadow memory, and Privacy and Data
/// are separate root routes beneath the same path, so each screen owns its app
/// bar and back action.
final featureModule = FeatureModule(
  id: 'settings',
  rootRoutes: [
    GoRoute(
      path: SettingsRoutes.settings,
      name: SettingsRoutes.name,
      builder: (context, state) => const SettingsScreen(),
    ),
    GoRoute(
      path: SettingsRoutes.privacy,
      name: SettingsRoutes.privacyName,
      builder: (context, state) => const PrivacyScreen(),
    ),
  ],
);
