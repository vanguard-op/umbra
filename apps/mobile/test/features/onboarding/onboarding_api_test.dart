import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:umbra/core/api/api_client.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/core/config/app_config.dart';
import 'package:umbra/features/onboarding/data/onboarding_api.dart';

import '../../core/support/fakes.dart';

void main() {
  const config = AppConfig(apiBaseUrl: 'https://api.test');

  OnboardingApi apiWith(MockClient client) {
    return OnboardingApi(
      ApiClient(
        httpClient: client,
        config: config,
        sessionStore: FakeSessionStore(
          tokens: AuthTokens(
            accessToken: 'access-1',
            refreshToken: 'refresh-1',
            expiresAt: DateTime.now().toUtc().add(const Duration(minutes: 20)),
          ),
        ),
      ),
    );
  }

  test('attestAge posts the statement and decodes the token', () async {
    late http.Request captured;
    final api = apiWith(
      MockClient((request) async {
        captured = request;
        return http.Response(
          jsonEncode({
            'attestationToken': 'token-1',
            'expiresAt': '2027-01-11T09:10:00Z',
          }),
          201,
        );
      }),
    );

    final result = await api.attestAge(isAdult: true);

    expect(result.attestationToken, 'token-1');
    expect(captured.method, 'POST');
    expect(captured.url.path, '/v1/auth/age-attestations');
    expect(jsonDecode(captured.body), {'isAdult': true});
  });

  test('register posts the attestation, challenge, and credential', () async {
    late http.Request captured;
    final api = apiWith(
      MockClient((request) async {
        captured = request;
        return http.Response(jsonEncode(testSessionJson()), 201);
      }),
    );

    final session = await api.register(
      email: 'ama@example.com',
      attestationToken: 'token-1',
      challengeId: 'challenge-1',
      credential: const {'id': 'credential-1', 'type': 'public-key'},
    );

    expect(session.user.id, 'user-1');
    expect(jsonDecode(captured.body), {
      'email': 'ama@example.com',
      'attestationToken': 'token-1',
      'challengeId': 'challenge-1',
      'credential': {'id': 'credential-1', 'type': 'public-key'},
    });
  });

  test('uploadProfilePhoto sends an authenticated multipart image', () async {
    late http.Request captured;
    final api = apiWith(
      MockClient((request) async {
        captured = request;
        return http.Response(
          jsonEncode({...testUserJson(), 'photoUrl': '/v1/users/me/photo'}),
          201,
        );
      }),
    );

    final user = await api.uploadProfilePhoto(
      bytes: Uint8List.fromList(const [137, 80, 78, 71]),
      filename: 'photo.png',
      contentType: 'image/png',
      replace: false,
    );

    expect(user.photoUrl, '/v1/users/me/photo');
    expect(captured.method, 'POST');
    expect(captured.url.path, '/v1/users/me/photo');
    expect(captured.headers['authorization'], 'Bearer access-1');
    final body = latin1.decode(captured.bodyBytes, allowInvalid: true);
    expect(body, contains('name="photo"'));
    expect(body, contains('filename="photo.png"'));
    expect(body.toLowerCase(), contains('content-type: image/png'));
  });

  test('replace uses PUT for an existing photo', () async {
    late http.Request captured;
    final api = apiWith(
      MockClient((request) async {
        captured = request;
        return http.Response(jsonEncode(testUserJson()), 200);
      }),
    );

    await api.uploadProfilePhoto(
      bytes: Uint8List.fromList(const [1, 2, 3]),
      filename: 'photo.webp',
      contentType: 'image/webp',
      replace: true,
    );

    expect(captured.method, 'PUT');
    expect(captured.url.path, '/v1/users/me/photo');
  });

  test('updateProfile patches the name, locale, and time zone', () async {
    late http.Request captured;
    final api = apiWith(
      MockClient((request) async {
        captured = request;
        return http.Response(
          jsonEncode({
            ...testUserJson(timeZone: 'America/New_York'),
            'displayName': 'Ama M.',
          }),
          200,
        );
      }),
    );

    final user = await api.updateProfile(
      displayName: 'Ama M.',
      locale: 'en-US',
      timeZone: 'America/New_York',
    );

    expect(user.timeZone, 'America/New_York');
    expect(captured.method, 'PATCH');
    expect(captured.url.path, '/v1/users/me');
    expect(jsonDecode(captured.body), {
      'displayName': 'Ama M.',
      'locale': 'en-US',
      'timeZone': 'America/New_York',
    });
  });

  test('previewShadow decodes the generated flag', () async {
    final api = apiWith(
      MockClient((request) async {
        return http.Response(
          jsonEncode({'text': 'A fixed example.', 'generated': false}),
          200,
        );
      }),
    );

    final preview = await api.previewShadow('warm');

    expect(preview.text, 'A fixed example.');
    expect(preview.generated, isFalse);
  });
}
