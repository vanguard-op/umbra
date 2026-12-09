import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:umbra/core/api/api_client.dart';
import 'package:umbra/core/config/app_config.dart';
import 'package:umbra/features/threads/data/thread_api.dart';
import 'package:umbra/features/threads/data/thread_models.dart';

import '../../core/support/fakes.dart';
import 'support/thread_fakes.dart';

class _SentRequest {
  const _SentRequest({
    required this.method,
    required this.path,
    this.body,
    this.query,
    this.idempotencyKey,
  });

  final String method;
  final String path;
  final Object? body;
  final Map<String, String>? query;
  final String? idempotencyKey;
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
      idempotencyKey: idempotencyKey,
    );
    requests.add(request);
    // Round-trips through JSON so the test sees the wire shape, not the
    // model graph the fake helper built.
    return jsonDecode(jsonEncode(responder(request)));
  }
}

void main() {
  test('reads the thread detail and the paged history with holds', () async {
    final client = _RecordingClient((request) {
      if (request.path.endsWith('/messages')) {
        return {
          'items': [
            {
              'message': threadMessage(id: 'held', status: 'held').toJson(),
              'hold': threadHold(messageId: 'held').toJson(),
            },
          ],
          'nextCursor': null,
        };
      }
      return threadDetail().toJson();
    });
    final api = ThreadApi(client);

    final detail = await api.getThread('thread-1');
    final page = await api.listMessages('thread-1', limit: 50);

    expect(detail.thread.id, 'thread-1');
    expect(detail.users, hasLength(2));
    expect(page.items.single.message.status, 'held');
    expect(
      page.items.single.hold?.reason,
      'The message describes self-harm intent.',
    );
    expect(client.requests.first.path, '/v1/threads/thread-1');
    expect(client.requests.last.path, '/v1/threads/thread-1/messages');
    expect(client.requests.last.query, {'limit': '50'});
  });

  test('sends an owner message with the replay-safe idempotency key', () async {
    final client = _RecordingClient(
      (request) => threadItem(
        message: threadMessage(
          id: 'sent',
          body: 'Dinner at 7?',
          senderType: 'human',
          senderUserId: 'user-1',
          disclosureLabel: '',
          status: 'sent',
        ),
      ).toJson(),
    );
    final api = ThreadApi(client);

    final sent = await api.sendMessage(
      'thread-1',
      body: 'Dinner at 7?',
      idempotencyKey: 'key-1',
    );

    expect(sent.message.body, 'Dinner at 7?');
    expect(client.requests.single.method, 'POST');
    expect(client.requests.single.path, '/v1/threads/thread-1/messages');
    expect(client.requests.single.body, {'body': 'Dinner at 7?'});
    expect(client.requests.single.idempotencyKey, 'key-1');
  });

  test('pauses a thread through the declared PATCH body', () async {
    final client = _RecordingClient(
      (request) => threadEntity(status: 'paused').toJson(),
    );
    final api = ThreadApi(client);

    final updated = await api.updateThread('thread-1', status: 'paused');

    expect(updated.status, 'paused');
    expect(client.requests.single.method, 'PATCH');
    expect(client.requests.single.body, {'status': 'paused'});
  });

  test('decides an approval with edits and an idempotency key', () async {
    final client = _RecordingClient((request) {
      return ThreadApprovalDecision(
        approval: threadApproval().approval.copyWith(status: 'approved'),
        action: threadApproval().action.copyWith(
          status: 'approved',
          description: 'Book a table for four.',
          costCents: 1800,
        ),
        previousAction: threadApproval().action,
      ).toJson();
    });
    final api = ThreadApi(client);

    final decision = await api.decideApproval(
      'approval-1',
      status: 'approved',
      edits: const ApprovalActionEdits(
        description: 'Book a table for four.',
        costCents: 1800,
      ),
      idempotencyKey: 'key-2',
    );

    expect(decision.previousAction?.costCents, 1250);
    expect(client.requests.single.path, '/v1/approvals/approval-1/decision');
    expect(client.requests.single.idempotencyKey, 'key-2');
    expect(client.requests.single.body, {
      'status': 'approved',
      'edits': {'description': 'Book a table for four.', 'costCents': 1800},
    });
  });

  test('withdraws consent and files a report against the thread', () async {
    final client = _RecordingClient((request) {
      if (request.path.startsWith('/v1/reports')) {
        return threadReport().toJson();
      }
      return threadFriendship(shadowConsent: 'none').toJson();
    });
    final api = ThreadApi(client);

    final friendship = await api.withdrawConsent('friendship-1');
    final report = await api.createReport(
      threadId: 'thread-1',
      category: 'impersonation',
      detail: 'The shadow claimed to be Ravi.',
    );

    expect(friendship.shadowConsent, 'none');
    expect(report.category, 'impersonation');
    expect(client.requests.first.method, 'PATCH');
    expect(client.requests.first.path, '/v1/friendships/friendship-1');
    expect(client.requests.first.body, {'shadowConsent': 'none'});
    expect(client.requests.last.path, '/v1/reports');
    expect(client.requests.last.body, {
      'threadId': 'thread-1',
      'category': 'impersonation',
      'detail': 'The shadow claimed to be Ravi.',
    });
  });

  test('encodes a thread identifier in the path', () async {
    final client = _RecordingClient((request) => threadDetail().toJson());
    final api = ThreadApi(client);

    await api.getThread('thread/with space');

    expect(client.requests.single.path, '/v1/threads/thread%2Fwith%20space');
  });

  test('lists every friendship so the consent lookup sees blocked and '
      'revoked rows', () async {
    final client = _RecordingClient(
      (request) => threadFriendshipPage().toJson(),
    );
    final api = ThreadApi(client);

    final page = await api.listFriendships();

    expect(page.items.single.friendship.shadowConsent, 'persistent');
    // A revoked friendship has to reach the screen so the ended notice can
    // render, so the lookup no longer narrows to accepted rows.
    expect(client.requests.single.query, {'limit': '100'});
  });

  test('keeps a status filter when one is requested', () async {
    final client = _RecordingClient(
      (request) => threadFriendshipPage().toJson(),
    );
    final api = ThreadApi(client);

    await api.listFriendships(status: 'accepted');

    expect(client.requests.single.query, {
      'limit': '100',
      'status': 'accepted',
    });
  });
}
