import 'package:go_router/go_router.dart';

import '../../app/router/feature_module.dart';
import 'presentation/thread_screen.dart';

/// Screen 8: the thread drill-down under Conversations (FEAT-004, FEAT-009,
/// FEAT-010, FEAT-011).
///
/// The route sits inside the Conversations branch so the signed-in shell and
/// its bottom navigation stay in place while a thread is open.
const _threadRouteName = 'thread';

final featureModule = FeatureModule(
  id: 'threads',
  tabRoutes: {
    AppShellTab.conversations: [
      GoRoute(
        path: ':threadId',
        name: _threadRouteName,
        builder: (context, state) => ThreadScreen(
          threadId: state.pathParameters['threadId'] ?? '',
          openApproval: state.uri.queryParameters['approval'] == '1',
          focusIntent: state.uri.queryParameters['focus'] == 'intent',
        ),
      ),
    ],
  },
);
