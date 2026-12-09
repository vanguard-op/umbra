import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:umbra/core/api/api_client.dart';
import 'package:umbra/core/config/app_config.dart';
import 'package:umbra/features/activity/data/activity_api.dart';

import '../../core/support/fakes.dart';
import 'support/activity_fakes.dart';

class _SentRequest {
  const _SentRequest({required this.method, required this.path, this.query});

  final String method;
  final String path;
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
    final request = _SentRequest(method: method, path: path, query: query);
    requests.add(request);
    return jsonDecode(jsonEncode(responder(request)));
  }
}

Object? _page(_SentRequest request) => {
  'items': [activityAction('action-1').toJson()],
  'nextCursor': null,
};

void main() {
  test('sends the Screen 15 date range as inclusive from and to bounds', () async {
    final client = _RecordingClient(_page);
    final api = ActivityApi(client);
    final from = DateTime.utc(2026, 12, 1);
    final to = DateTime.utc(2026, 12, 5, 23, 59, 59, 999, 999);

    await api.listActions(
      statuses: const ['executed'],
      category: 'scheduling',
      from: from,
      to: to,
    );

    expect(client.requests.single.path, '/v1/actions');
    expect(client.requests.single.query, {
      'limit': '100',
      'status': 'executed',
      'category': 'scheduling',
      'from': from.toUtc().toIso8601String(),
      'to': to.toUtc().toIso8601String(),
    });
  });

  test('a merged status request carries the range on every page', () async {
    final client = _RecordingClient(_page);
    final api = ActivityApi(client);
    final from = DateTime.utc(2026, 12, 1);
    final to = DateTime.utc(2026, 12, 5, 23, 59);

    await api.listActions(
      statuses: const ['failed', 'cancelled'],
      from: from,
      to: to,
    );

    expect(client.requests, hasLength(2));
    expect(
      [for (final request in client.requests) request.query!['status']],
      ['failed', 'cancelled'],
    );
    for (final request in client.requests) {
      expect(request.query!['from'], from.toUtc().toIso8601String());
      expect(request.query!['to'], to.toUtc().toIso8601String());
    }
  });

  test('All time leaves both bounds out of the request', () async {
    final client = _RecordingClient(_page);
    final api = ActivityApi(client);

    await api.listActions();

    expect(client.requests.single.query, {'limit': '100'});
  });
}
