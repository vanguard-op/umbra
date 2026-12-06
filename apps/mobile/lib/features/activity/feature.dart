import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import 'activity_routes.dart';
import 'presentation/action_detail_screen.dart';
import 'presentation/action_log_screen.dart';

/// Screens 15 and 16: the Activity tab and one action's detail (FEAT-008).
///
/// The log fills the shell's declared Activity destination, replacing the
/// Phase 1 fallback. The detail is nested under the tab path so the deep link
/// `/activity/:actionId` resolves inside the same branch.
final featureModule = FeatureModule(
  id: 'activity',
  tabScreens: {
    AppShellTab.activity: (context) => const ActionLogScreen(),
  },
  tabRoutes: {
    AppShellTab.activity: [
      GoRoute(
        path: ':actionId',
        name: ActivityRoutes.detailName,
        builder: (context, state) => ActionDetailScreen(
          actionId: state.pathParameters['actionId'] ?? '',
        ),
      ),
    ],
  },
);
