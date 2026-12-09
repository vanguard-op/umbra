import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:umbra/core/api/api_client.dart';
import 'package:umbra/core/config/app_config.dart';
import 'package:umbra/features/friends/data/friends_api.dart';

import '../../core/support/fakes.dart';
import 'support/friends_fakes.dart';

class _SentRequest {
  const _SentRequest({
    required this.method,
    required this.path,
    this.body,
    this.query,
  });

  final String method;
  final String path;
  final Object? body;
  final Map<String, String>? query;
}

class _RecordingClient extends ApiClient {
  _RecordingClient(this.responder)
    : super(
        httpClient: http.Client(),
        config: const AppConfig(apiBaseUrl: 'https://api.test'),
        sessionStore: FakeSessionStore(),
      );

  final Object? Function(_SentRequest request) responder;
  final List<_SentRequest> requests = [];

  @override
  Future<Object?> send({
    required String method,
    required String path,
    Object? body,
    Map<String, String>? query,
    String? idempotencyKey,
    bool authenticated = true,
    bool refreshOnUnauthorized = true,
  }) async {
    final request = _SentRequest(
      method: method,
      path: path,
      body: body,
      query: query,
    );
    requests.add(request);
    return jsonDecode(jsonEncode(responder(request)));
  }
}

void main() {
  test(
    'reads accepted and pending friendships with their counterpart',
    () async {
      final client = _RecordingClient(
        (request) => {
          'items': [
            friendshipItem(
              'friendship-1',
              status: 'accepted',
              consent: 'persistent',
              name: 'Ravi Menon',
            ).toJson(),
          ],
          'nextCursor': null,
        },
      );
      final api = FriendsApi(client);

      final page = await api.listFriendships(status: 'accepted');

      expect(page.items.single.friendship.id, 'friendship-1');
      expect(page.items.single.friendship.shadowConsent, 'persistent');
      expect(page.items.single.counterpart.displayName, 'Ravi Menon');
      expect(client.requests.single.path, '/v1/friendships');
      expect(client.requests.single.query, {
        'limit': '100',
        'status': 'accepted',
      });
    },
  );

  test('reads the owner groups Screen 9 uses as policy scopes', () async {
    final client = _RecordingClient(
      (request) => {
        'items': [friendGroup('group-1', name: 'Close friends').toJson()],
        'nextCursor': null,
      },
    );

    final page = await FriendsApi(client).listFriendGroups();

    expect(page.items.single.name, 'Close friends');
    expect(client.requests.single.path, '/v1/friend-groups');
  });

  test('accepting carries the decision and the chosen consent', () async {
    final client = _RecordingClient(
      (request) => friendshipItem(
        'friendship-1',
        status: 'accepted',
        consent: 'one_time',
      ).friendship.toJson(),
    );

    final decided = await FriendsApi(client).decideFriendship(
      'friendship-1',
      status: 'accepted',
      shadowConsent: 'one_time',
    );

    expect(decided.status, 'accepted');
    expect(decided.shadowConsent, 'one_time');
    expect(client.requests.single.method, 'POST');
    expect(
      client.requests.single.path,
      '/v1/friendships/friendship-1/decision',
    );
    expect(client.requests.single.body, {
      'status': 'accepted',
      'shadowConsent': 'one_time',
    });
  });

  test(
    'changing consent PATCHes the scope and decodes the friendship',
    () async {
      final client = _RecordingClient(
        (request) => friendshipItem(
          'friendship-1',
          status: 'accepted',
          consent: 'none',
        ).friendship.toJson(),
      );

      final updated = await FriendsApi(client)
          .updateConsent('friendship-1', shadowConsent: 'none');

      expect(updated.shadowConsent, 'none');
      expect(client.requests.single.method, 'PATCH');
      expect(client.requests.single.path, '/v1/friendships/friendship-1');
      expect(client.requests.single.body, {'shadowConsent': 'none'});
    },
  );

  test('removing a friend DELETEs the friendship', () async {
    final client = _RecordingClient((request) => const <String, Object?>{});

    await FriendsApi(client).revokeFriendship('friendship-1');

    expect(client.requests.single.method, 'DELETE');
    expect(client.requests.single.path, '/v1/friendships/friendship-1');
    expect(client.requests.single.body, isNull);
  });

  test('declining sends no consent scope and no reason', () async {
    final client = _RecordingClient(
      (request) => friendshipItem(
        'friendship-1',
        status: 'declined',
      ).friendship.toJson(),
    );

    await FriendsApi(client)
        .decideFriendship('friendship-1', status: 'declined');

    expect(client.requests.single.body, {'status': 'declined'});
  });

  test('creates the single-use invite and reads its one-time token', () async {
    final client = _RecordingClient(
      (request) => {
        'invite': inviteEntity('invite-1').toJson(),
        'token': 'token-1',
      },
    );

    final link = await FriendsApi(client).createInvite();

    expect(link.token, 'token-1');
    expect(link.invite.status, 'pending');
    expect(client.requests.single.method, 'POST');
    expect(client.requests.single.path, '/v1/invites');
    expect(client.requests.single.body, isNull);
  });

  test('emailing an invite sends the address C-001 validates', () async {
    final client = _RecordingClient(
      (request) => {
        'invite': inviteEntity('invite-1', email: 'ravi@example.com').toJson(),
        'token': 'token-1',
      },
    );

    await FriendsApi(client).createInvite(invitedEmail: 'ravi@example.com');

    expect(client.requests.single.body, {'invitedEmail': 'ravi@example.com'});
  });

  test('lists recent invitations and parses their lifecycle', () async {
    final client = _RecordingClient(
      (request) => {
        'items': [
          inviteEntity('invite-1', email: 'ravi@example.com').toJson(),
          inviteEntity('invite-2', status: 'expired').toJson(),
        ],
        'nextCursor': null,
      },
    );

    final page = await FriendsApi(client).listInvites();

    expect(page.items, hasLength(2));
    expect(page.items.first.invitedEmail, 'ravi@example.com');
    expect(page.items.last.status, 'expired');
    expect(client.requests.single.path, '/v1/invites');
    expect(client.requests.single.query, {'limit': '100'});
  });
}
