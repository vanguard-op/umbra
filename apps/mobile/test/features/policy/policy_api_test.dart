import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:umbra/core/api/api_client.dart';
import 'package:umbra/core/config/app_config.dart';
import 'package:umbra/features/policy/data/policy_api.dart';
import 'package:umbra/features/policy/data/policy_models.dart';

import '../../core/support/fakes.dart';
import 'support/policy_fakes.dart';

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
  test('lists the rules with the declared limit', () async {
    final client = _RecordingClient(
      (request) => {
        'items': [policyRule('rule-1').toJson()],
        'nextCursor': null,
      },
    );
    final api = PolicyApi(client);

    final page = await api.listRules();

    expect(page.items.single.id, 'rule-1');
    expect(client.requests.single.method, 'GET');
    expect(client.requests.single.path, '/v1/policy-rules');
    expect(client.requests.single.query, {'limit': '100'});
  });

  test('reads and deletes one rule with an encoded identifier', () async {
    final client = _RecordingClient((request) => policyRule('rule-1').toJson());
    final api = PolicyApi(client);

    await api.getRule('rule/with space');
    await api.deleteRule('rule/with space');

    expect(client.requests.first.path, '/v1/policy-rules/rule%2Fwith%20space');
    expect(client.requests.last.method, 'DELETE');
  });

  test('creates a rule from the draft body', () async {
    final client = _RecordingClient((request) {
      return policyRule(
        'rule-new',
        scopeType: 'group',
        scopeId: 'group-1',
        actionCategory: 'purchases',
        decision: 'ask',
      ).toJson();
    });
    final api = PolicyApi(client);

    await api.createRule(
      const PolicyRuleDraft(
        scopeType: 'group',
        scopeId: 'group-1',
        actionCategory: 'purchases',
        decision: 'ask',
        spendLimitCents: 5000,
        quietStart: '22:00',
        quietEnd: '07:00',
      ),
    );

    expect(client.requests.single.method, 'POST');
    expect(client.requests.single.path, '/v1/policy-rules');
    expect(client.requests.single.body, {
      'scopeType': 'group',
      'scopeId': 'group-1',
      'actionCategory': 'purchases',
      'decision': 'ask',
      'spendLimitCents': 5000,
      'quietStart': '22:00',
      'quietEnd': '07:00',
    });
  });

  test('clears a saved limit and window through the update body', () async {
    final client = _RecordingClient((request) => policyRule('rule-1').toJson());
    final api = PolicyApi(client);

    await api.updateRule(
      const PolicyRuleDraft(
        ruleId: 'rule-1',
        scopeType: 'global',
        actionCategory: 'purchases',
        decision: 'allow',
        clearSpendLimit: true,
        clearQuietWindow: true,
      ),
    );

    expect(client.requests.single.method, 'PATCH');
    expect(client.requests.single.path, '/v1/policy-rules/rule-1');
    expect(client.requests.single.body, {
      'scopeType': 'global',
      'actionCategory': 'purchases',
      'decision': 'allow',
      'spendLimitCents': null,
      'quietStart': '00:00',
      'quietEnd': '00:00',
    });
  });

  test(
    'loads accepted friendship and group names for the scope select',
    () async {
      final client = _RecordingClient((request) {
        if (request.path == '/v1/friendships') {
          return {
            'items': [
              {
                'friendship': {
                  'id': 'friendship-1',
                  'requesterId': 'user-1',
                  'addresseeId': 'user-2',
                  'status': 'accepted',
                  'shadowConsent': 'persistent',
                  'createdAt': policyTestNow.toIso8601String(),
                },
                'counterpart': {'id': 'user-2', 'displayName': 'Ravi Menon'},
              },
            ],
            'nextCursor': null,
          };
        }
        return {
          'items': [
            {'id': 'group-1', 'name': 'Climbing', 'ownerId': 'user-1'},
          ],
          'nextCursor': null,
        };
      });
      final api = PolicyApi(client);

      final scopes = await api.loadScopes();

      expect(scopes.friendships, {'friendship-1': 'Ravi Menon'});
      expect(scopes.groups, {'group-1': 'Climbing'});
      expect(client.requests.first.query, {
        'status': 'accepted',
        'limit': '100',
      });
      expect(client.requests.last.query, {'limit': '100'});
    },
  );
}
