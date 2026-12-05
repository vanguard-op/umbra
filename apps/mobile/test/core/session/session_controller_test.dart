import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/core/config/app_config.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';

import '../support/fakes.dart';

void main() {
  const config = AppConfig(apiBaseUrl: 'https://api.test');

  AuthTokens validTokens() => AuthTokens(
    accessToken: 'access-1',
    refreshToken: 'refresh-1',
    expiresAt: DateTime.now().toUtc().add(const Duration(minutes: 20)),
  );

  ProviderContainer containerWith({
    required FakeSessionStore store,
    required MockClient httpClient,
  }) {
    final container = ProviderContainer(
      overrides: [
        appConfigProvider.overrideWithValue(config),
        sessionStoreProvider.overrideWithValue(store),
        httpClientProvider.overrideWithValue(httpClient),
      ],
    );
    addTearDown(container.dispose);
    return container;
  }

  test('restores a signed-in owner from the secure session', () async {
    final store = FakeSessionStore(tokens: validTokens());
    final container = containerWith(
      store: store,
      httpClient: MockClient(
        (request) async => http.Response(
          jsonEncode(testUserJson()),
          200,
          headers: {'content-type': 'application/json'},
        ),
      ),
    );

    final state = await container.read(sessionControllerProvider.future);

    expect(state, isA<SignedIn>());
    expect(state.user?.id, 'user-1');
    expect(store.cachedUser?.id, 'user-1');
  });

  test('returns SignedOut when no credential is stored', () async {
    final store = FakeSessionStore();
    final container = containerWith(
      store: store,
      httpClient: MockClient((request) async => http.Response('{}', 500)),
    );

    final state = await container.read(sessionControllerProvider.future);

    expect(state, isA<SignedOut>());
  });

  test('keeps the cached identity when the device is offline', () async {
    final store = FakeSessionStore(tokens: validTokens(), user: testUser());
    final container = containerWith(
      store: store,
      httpClient: MockClient(
        (request) async => throw http.ClientException('offline'),
      ),
    );

    final state = await container.read(sessionControllerProvider.future);

    expect(state, isA<SignedIn>());
    expect(state.user?.displayName, 'Ama Mensah');
    expect(store.current, isNotNull);
  });

  test(
    'an expired token on an offline launch still restores the cached owner',
    () async {
      final store = FakeSessionStore(
        tokens: AuthTokens(
          accessToken: 'access-old',
          refreshToken: 'refresh-old',
          expiresAt: DateTime.now().toUtc().subtract(
            const Duration(minutes: 5),
          ),
        ),
        user: testUser(),
      );
      final container = containerWith(
        store: store,
        httpClient: MockClient(
          (request) async => throw http.ClientException('offline'),
        ),
      );

      final state = await container.read(sessionControllerProvider.future);

      expect(state, isA<SignedIn>());
      expect(state.user?.id, 'user-1');
    },
  );

  test('sign-in stores the session and user; sign-out clears both', () async {
    final store = FakeSessionStore();
    final container = containerWith(
      store: store,
      httpClient: MockClient((request) async => http.Response('', 204)),
    );
    await container.read(sessionControllerProvider.future);

    await container
        .read(sessionControllerProvider.notifier)
        .signIn(
          Session(
            accessToken: 'access-9',
            refreshToken: 'refresh-9',
            expiresIn: 1800,
            user: testUser(),
          ),
        );

    expect(container.read(sessionControllerProvider).value, isA<SignedIn>());
    expect(store.current?.accessToken, 'access-9');
    expect(store.current?.refreshToken, 'refresh-9');

    await container.read(sessionControllerProvider.notifier).signOut();

    expect(container.read(sessionControllerProvider).value, isA<SignedOut>());
    expect(store.current, isNull);
    expect(store.cachedUser, isNull);
  });
}
