import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import '../threads/presentation/conversations_screen.dart';
import 'presentation/digest_routes.dart';
import 'presentation/digest_screen.dart';
import 'presentation/home_screen.dart';

/// Screens 6, 7, and 27: the signed-in Home decision surface, the
/// Conversations list, and the digest drill-down (FEAT-004, FEAT-007,
/// FEAT-012).
///
/// The Conversations screen keeps its declared path and file, while the read
/// models and controllers it shares with Home live with this module for the
/// Phase 1 slice. The thread screen itself (Screen 8) is registered by the
/// threads feature, and the digest is a root route so its back action returns
/// to the card that opened it.
final featureModule = FeatureModule(
  id: 'home',
  rootRoutes: [
    GoRoute(
      path: DigestRoutes.digest,
      name: DigestRoutes.name,
      builder: (context, state) => DigestScreen(
        digestId: state.uri.queryParameters['digest'],
      ),
    ),
  ],
  tabScreens: {
    AppShellTab.home: (context) => const HomeScreen(),
    AppShellTab.conversations: (context) => const ConversationsScreen(),
  },
);
