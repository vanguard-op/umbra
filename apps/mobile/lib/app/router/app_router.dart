import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/session/session_providers.dart';
import '../../core/widgets/umbra_state_views.dart';
import '../../l10n/app_localizations.dart';
import '../shell/app_shell.dart';
import '../shell/shell_tab_fallback.dart';
import '../shell/signed_out_landing.dart';
import 'app_route.dart';
import 'feature_manifest.g.dart';
import 'feature_module.dart';
import 'router_guard.dart';

/// Every feature module the generated manifest discovered.
final featureModulesProvider = Provider<List<FeatureModule>>(
  (ref) => appFeatureModules,
);

/// The app's single route table.
///
/// The core owns the auth gates, the signed-in shell, and the fallback states;
/// feature modules contribute their screens through [FeatureModule]. Guards
/// re-evaluate on every session change without rebuilding the router, so an
/// in-flight screen keeps its state while the session refreshes.
final appRouterProvider = Provider<GoRouter>((ref) {
  final refresh = ValueNotifier<int>(0);
  ref.listen(sessionStateProvider, (previous, next) => refresh.value++);
  ref.onDispose(refresh.dispose);

  final modules = ref.watch(featureModulesProvider);
  final router = GoRouter(
    initialLocation: AppRoute.welcome.path,
    refreshListenable: refresh,
    debugLogDiagnostics: kDebugMode,
    redirect: (context, state) => appRedirect(
      session: ref.read(sessionStateProvider),
      location: state.uri.toString(),
    ),
    routes: _buildRoutes(modules),
    errorBuilder: (context, state) => RouteErrorScreen(error: state.error),
  );
  ref.onDispose(router.dispose);
  return router;
});

List<RouteBase> _buildRoutes(List<FeatureModule> modules) {
  final rootRoutes = <RouteBase>[
    if (!_contributes(modules, AppRoute.welcome.path))
      GoRoute(
        path: AppRoute.welcome.path,
        name: AppRoute.welcome.name,
        builder: (context, state) =>
            SignedOutLanding(onContinue: () => context.go(AppRoute.age.path)),
      ),
    if (!_contributes(modules, AppRoute.age.path))
      GoRoute(
        path: AppRoute.age.path,
        name: AppRoute.age.name,
        builder: (context, state) => const SignedOutLanding(),
      ),
    if (!_contributes(modules, AppRoute.signUp.path))
      GoRoute(
        path: AppRoute.signUp.path,
        name: AppRoute.signUp.name,
        builder: (context, state) => const SignedOutLanding(),
      ),
    if (!_contributes(modules, AppRoute.profile.path))
      GoRoute(
        path: AppRoute.profile.path,
        name: AppRoute.profile.name,
        builder: (context, state) => const SignedOutLanding(),
      ),
    if (!_contributes(modules, AppRoute.shadowIntro.path))
      GoRoute(
        path: AppRoute.shadowIntro.path,
        name: AppRoute.shadowIntro.name,
        builder: (context, state) => const SignedOutLanding(),
      ),
    for (final module in modules) ...module.rootRoutes,
    _shellRoute(modules),
  ];
  return rootRoutes;
}

StatefulShellRoute _shellRoute(List<FeatureModule> modules) {
  return StatefulShellRoute.indexedStack(
    builder: (context, state, navigationShell) =>
        AppShell(navigationShell: navigationShell),
    branches: [
      for (final tab in AppShellTab.values)
        StatefulShellBranch(
          routes: [
            GoRoute(
              path: tab.path,
              name: tab.routeName,
              builder: (context, state) => _tabScreen(modules, tab)(context),
              routes: _tabRoutes(modules, tab),
            ),
          ],
        ),
    ],
  );
}

WidgetBuilder _tabScreen(List<FeatureModule> modules, AppShellTab tab) {
  for (final module in modules) {
    final builder = module.tabScreens[tab];
    if (builder != null) {
      return builder;
    }
  }
  return (context) => ShellTabFallback(tab: tab);
}

List<RouteBase> _tabRoutes(List<FeatureModule> modules, AppShellTab tab) {
  return [for (final module in modules) ...?module.tabRoutes[tab]];
}

bool _contributes(List<FeatureModule> modules, String path) {
  return modules.any(
    (module) => module.rootRoutes.any(
      (route) => route is GoRoute && route.path == path,
    ),
  );
}

/// The unmatched deep-link state; it keeps the user inside the app.
class RouteErrorScreen extends StatelessWidget {
  const RouteErrorScreen({super.key, required this.error});

  final GoException? error;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Scaffold(
      body: SafeArea(
        child: UmbraEmptyState(
          icon: Icons.link_off,
          headline: l10n.routeErrorHeadline,
          body: l10n.routeErrorBody,
          actionLabel: l10n.routeErrorAction,
          onAction: () => context.go(AppRoute.home.path),
        ),
      ),
    );
  }
}
