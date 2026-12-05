import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;

import '../api/api_client.dart';
import '../api/auth_api.dart';
import '../config/app_config.dart';
import '../storage/session_store.dart';
import 'session_controller.dart';
import 'session_state.dart';

/// The platform secure store. Tests override this with an in-memory fake.
final sessionStoreProvider = Provider<SessionStore>((ref) {
  final store = SecureSessionStore();
  ref.onDispose(store.dispose);
  return store;
});

/// A single HTTP client for the app; closed with the provider scope.
final httpClientProvider = Provider<http.Client>((ref) {
  final client = http.Client();
  ref.onDispose(client.close);
  return client;
});

final apiClientProvider = Provider<ApiClient>((ref) {
  return ApiClient(
    httpClient: ref.watch(httpClientProvider),
    config: ref.watch(appConfigProvider),
    sessionStore: ref.watch(sessionStoreProvider),
  );
});

final authApiProvider = Provider<AuthApi>(
  (ref) => AuthApi(ref.watch(apiClientProvider)),
);

final sessionControllerProvider =
    AsyncNotifierProvider<SessionController, SessionState>(
      SessionController.new,
    );

/// The router watches this projection; tests override it with a fixed state so
/// route guards can be exercised without the secure store or the network.
final sessionStateProvider = Provider<AsyncValue<SessionState>>(
  (ref) => ref.watch(sessionControllerProvider),
);
