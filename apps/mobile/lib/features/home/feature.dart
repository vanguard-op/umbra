import '../../app/router/feature_module.dart';
import '../threads/presentation/conversations_screen.dart';
import 'presentation/home_screen.dart';

/// Screens 6 and 7: the signed-in Home decision surface and the Conversations
/// list (FEAT-004, FEAT-007).
///
/// The Conversations screen keeps its declared path and file, while the read
/// models and controllers it shares with Home live with this module for the
/// Phase 1 slice. The thread screen itself (Screen 8) is registered by the
/// threads feature.
final featureModule = FeatureModule(
  id: 'home',
  tabScreens: {
    AppShellTab.home: (context) => const HomeScreen(),
    AppShellTab.conversations: (context) => const ConversationsScreen(),
  },
);
