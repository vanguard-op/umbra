import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/session/session_state.dart';
import 'app_route.dart';

/// The auth and onboarding gates as one pure function so the rules are tested
/// without building a router (mobile area rules: go_router owns navigation).
///
/// - A signed-out visitor reaching a protected route is sent to Welcome with a
///   return path it can resume after sign-in.
/// - A signed-in account that has not attested adulthood is held at Age
///   Attestation (FEAT-001, Screen 2).
/// - A signed-in, attested owner at an auth entry route is sent to Home.
String? appRedirect({
  required AsyncValue<SessionState> session,
  required String location,
}) {
  final loading = session.isLoading;
  if (loading) {
    return null;
  }

  final user = session.value?.user;
  final uri = Uri.tryParse(location) ?? Uri(path: '/');
  final path = uri.path.isEmpty ? '/' : uri.path;

  if (user == null) {
    if (_isPublic(path)) {
      return null;
    }
    if (path == '/') {
      return AppRoute.welcome.path;
    }
    return Uri(
      path: AppRoute.welcome.path,
      queryParameters: {'from': location},
    ).toString();
  }

  if (needsAgeAttestation(user)) {
    return path == AppRoute.age.path ? null : AppRoute.age.path;
  }

  if (_isAuthEntry(path) || path == '/') {
    final target = safeReturnPath(uri.queryParameters['from']);
    return target ?? AppRoute.home.path;
  }

  return null;
}

bool _isPublic(String path) =>
    publicRoutePaths.contains(path) ||
    path == AppRoute.age.path ||
    path == AppRoute.signUp.path ||
    path.startsWith('/invite/');

bool _isAuthEntry(String path) =>
    path == AppRoute.welcome.path ||
    path == AppRoute.age.path ||
    path == AppRoute.signUp.path;

/// Accepts only an internal absolute path; a crafted `from` parameter cannot
/// send the app to another host.
String? safeReturnPath(String? from) {
  if (from == null || from.isEmpty) {
    return null;
  }
  if (!from.startsWith('/') || from.startsWith('//')) {
    return null;
  }
  final uri = Uri.tryParse(from);
  if (uri == null || uri.hasScheme || uri.host.isNotEmpty) {
    return null;
  }
  if (uri.path == AppRoute.welcome.path ||
      uri.path == AppRoute.age.path ||
      uri.path == AppRoute.signUp.path ||
      uri.path == '/') {
    return null;
  }
  return from;
}
