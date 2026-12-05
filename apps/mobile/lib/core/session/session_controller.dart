import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../api/api_failure.dart';
import '../api/api_models.dart';
import 'session_providers.dart';
import 'session_state.dart';

/// Restores, refreshes, and ends the C-001 bearer session.
///
/// Expired access tokens are renewed once by [ApiClient] when a request is
/// rejected with 401; this controller owns the signed-in identity and the
/// secure-store lifecycle (NFR-019).
class SessionController extends AsyncNotifier<SessionState> {
  @override
  Future<SessionState> build() async {
    final store = ref.watch(sessionStoreProvider);
    await store.ensureLoaded();
    store.addListener(_onStoreChanged);
    ref.onDispose(() => store.removeListener(_onStoreChanged));

    final tokens = store.current;
    if (tokens == null) {
      return const SignedOut();
    }

    final cached = store.cachedUser;
    if (tokens.needsRefresh) {
      final refreshed = await ref.read(apiClientProvider).refreshTokens();
      if (!refreshed) {
        if (store.current == null) {
          return const SignedOut();
        }
        // The refresh failed because the device is offline; keep the cached
        // identity so cached screens stay reachable (Screen 6 Offline state).
        return cached == null ? const SignedOut() : SignedIn(cached);
      }
    }

    try {
      final user = await ref.read(authApiProvider).currentUser();
      await store.saveUser(user);
      return SignedIn(user);
    } on ApiException catch (error) {
      if (error.failure is UnauthorizedFailure) {
        await store.clear();
        return const SignedOut();
      }
      // Offline or a transient server failure: keep the cached identity so the
      // signed-in shell can show its cached content (Screen 6 Offline state).
      return cached == null ? const SignedOut() : SignedIn(cached);
    }
  }

  void _onStoreChanged() {
    final store = ref.read(sessionStoreProvider);
    if (store.current == null && state.value is SignedIn) {
      state = const AsyncData(SignedOut());
    }
  }

  /// Completes sign-in after C-001 issues a session.
  Future<void> signIn(Session session) async {
    final store = ref.read(sessionStoreProvider);
    await store.save(AuthTokens.fromSession(session), user: session.user);
    state = AsyncData(SignedIn(session.user));
  }

  /// Ends the session locally even when the server cannot be reached, so a
  /// shared device never keeps a usable credential.
  Future<void> signOut() async {
    try {
      await ref.read(authApiProvider).signOut();
    } on ApiException {
      // The local credential is cleared regardless; the server can revoke it
      // on the next request.
    }
    await ref.read(sessionStoreProvider).clear();
    state = const AsyncData(SignedOut());
  }

  /// Replaces the signed-in projection after a profile edit or attestation.
  Future<void> updateUser(User user) async {
    await ref.read(sessionStoreProvider).saveUser(user);
    state = AsyncData(SignedIn(user));
  }
}
