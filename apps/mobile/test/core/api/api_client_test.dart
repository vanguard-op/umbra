import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:umbra/core/api/api_client.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/core/config/app_config.dart';

import '../support/fakes.dart';

void main() {
  const config = AppConfig(apiBaseUrl: 'https://api.test');
  late FakeSessionStore store;

  ApiClient clientWith(MockClient httpClient) {
    store = FakeSessionStore(
      tokens: AuthTokens(
        accessToken: 'access-1',
        refreshToken: 'refresh-1',
        expiresAt: DateTime.now().toUtc().add(const Duration(minutes: 20)),
      ),
    );
    return ApiClient(
      httpClient: httpClient,
      config: config,
      sessionStore: store,
    );
  }

  test('attaches the bearer token and a correlation id', () async {
    late http.Request captured;
    final client = clientWith(
      MockClient((request) async {
        captured = request;
        return http.Response(
          jsonEncode(testUserJson()),
          200,
          headers: {'content-type': 'application/json'},
        );
      }),
    );

    final user = User.fromJson(await client.getJson('/v1/users/me'));

    expect(user.id, 'user-1');
    expect(captured.headers['authorization'], 'Bearer access-1');
    expect(captured.headers['x-correlation-id'], isNotEmpty);
    expect(captured.url.toString(), 'https://api.test/v1/users/me');
  });

  test(
    'refreshes once on 401 and replays the request with the new token',
    () async {
      var refreshCalls = 0;
      var userCalls = 0;
      final client = clientWith(
        MockClient((request) async {
          if (request.url.path == '/v1/auth/refresh') {
            refreshCalls++;
            final body = jsonDecode(request.body) as Map<String, Object?>;
            expect(body['refreshToken'], 'refresh-1');
            return http.Response(
              jsonEncode(
                testSessionJson(
                  accessToken: 'access-2',
                  refreshToken: 'refresh-2',
                ),
              ),
              200,
              headers: {'content-type': 'application/json'},
            );
          }
          userCalls++;
          if (request.headers['authorization'] == 'Bearer access-1') {
            return http.Response(
              jsonEncode({
                'type': 'https://umbra.app/problems/unauthorized',
                'title': 'Unauthorized',
                'status': 401,
                'detail': 'The access token expired.',
                'correlationId': 'corr-401',
              }),
              401,
              headers: {'content-type': 'application/problem+json'},
            );
          }
          return http.Response(
            jsonEncode(testUserJson()),
            200,
            headers: {'content-type': 'application/json'},
          );
        }),
      );

      final user = User.fromJson(await client.getJson('/v1/users/me'));

      expect(user.displayName, 'Ama Mensah');
      expect(refreshCalls, 1);
      expect(userCalls, 2);
      expect(store.current?.accessToken, 'access-2');
      expect(store.current?.refreshToken, 'refresh-2');
    },
  );

  test(
    'a rejected refresh clears the session and returns Unauthorized',
    () async {
      final client = clientWith(
        MockClient((request) async {
          return http.Response(
            jsonEncode({
              'type': 'https://umbra.app/problems/unauthorized',
              'title': 'Unauthorized',
              'status': 401,
              'detail': 'The refresh token is revoked.',
              'correlationId': 'corr-refresh',
            }),
            401,
            headers: {'content-type': 'application/problem+json'},
          );
        }),
      );

      await expectLater(
        client.getJson('/v1/users/me'),
        throwsA(
          isA<ApiException>().having(
            (error) => error.failure,
            'failure',
            isA<UnauthorizedFailure>(),
          ),
        ),
      );
      expect(store.current, isNull);
    },
  );

  test('maps a 422 problem to field validation failures', () async {
    final client = clientWith(
      MockClient((request) async {
        return http.Response(
          jsonEncode({
            'type': 'https://umbra.app/problems/validation',
            'title': 'Validation failed',
            'status': 422,
            'detail': 'Check the highlighted fields.',
            'correlationId': 'corr-422',
            'errors': {
              'email': ['Enter a valid email address.'],
            },
          }),
          422,
          headers: {'content-type': 'application/problem+json'},
        );
      }),
    );

    try {
      await client.patchJson('/v1/users/me', body: {'email': 'nope'});
      fail('expected a typed failure');
    } on ApiException catch (error) {
      final failure = error.failure;
      expect(failure, isA<ValidationFailure>());
      expect(failure.correlationId, 'corr-422');
      expect((failure as ValidationFailure).fields['email'], [
        'Enter a valid email address.',
      ]);
    }
  });

  test('carries Retry-After on a 429', () async {
    final client = clientWith(
      MockClient((request) async {
        return http.Response(
          jsonEncode({
            'type': 'https://umbra.app/problems/rate-limited',
            'title': 'Too many requests',
            'status': 429,
            'detail': 'Slow down.',
            'correlationId': 'corr-429',
          }),
          429,
          headers: {
            'content-type': 'application/problem+json',
            'retry-after': '12',
          },
        );
      }),
    );

    try {
      await client.getJson('/v1/users/me');
      fail('expected a typed failure');
    } on ApiException catch (error) {
      expect(error.failure, isA<RateLimitedFailure>());
      expect(
        (error.failure as RateLimitedFailure).retryAfter,
        const Duration(seconds: 12),
      );
    }
  });

  test('reports a network exception as NetworkFailure', () async {
    final client = clientWith(
      MockClient((request) async => throw http.ClientException('offline')),
    );

    try {
      await client.getJson('/v1/users/me');
      fail('expected a typed failure');
    } on ApiException catch (error) {
      expect(error.failure, isA<NetworkFailure>());
    }
  });

  test(
    'reports a malformed success body as MalformedResponseFailure',
    () async {
      final client = clientWith(
        MockClient((request) async => http.Response('not json', 200)),
      );

      try {
        await client.getJson('/v1/users/me');
        fail('expected a typed failure');
      } on ApiException catch (error) {
        expect(error.failure, isA<MalformedResponseFailure>());
      }
    },
  );

  test('sends the idempotency key on a queued write', () async {
    late http.Request captured;
    final client = clientWith(
      MockClient((request) async {
        captured = request;
        return http.Response(
          '{}',
          201,
          headers: {'content-type': 'application/json'},
        );
      }),
    );

    await client.postJson(
      '/v1/threads/thread-1/messages',
      body: {'body': 'Hello'},
      idempotencyKey: 'idem-1',
    );

    expect(captured.headers['idempotency-key'], 'idem-1');
  });

  test(
    'a missing base URL is a configuration failure, not a network call',
    () async {
      final client = ApiClient(
        httpClient: MockClient((request) async => http.Response('{}', 200)),
        config: const AppConfig(apiBaseUrl: ''),
        sessionStore: FakeSessionStore(),
      );

      try {
        await client.getJson('/v1/users/me');
        fail('expected a typed failure');
      } on ApiException catch (error) {
        expect(error.failure, isA<ConfigurationFailure>());
      }
    },
  );
}
