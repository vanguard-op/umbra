import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:umbra/core/api/api_client.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/config/app_config.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/storage/outbox_store.dart';

import '../support/fakes.dart';

class MemoryOutboxStore implements OutboxStore {
  List<OutboxEntry> entries = [];

  @override
  Future<List<OutboxEntry>> read() async => List.of(entries);

  @override
  Future<void> write(List<OutboxEntry> entries) async {
    this.entries = List.of(entries);
  }
}

class FakeApiClient extends ApiClient {
  FakeApiClient(this.handler)
    : super(
        httpClient: http.Client(),
        config: const AppConfig(apiBaseUrl: 'https://api.test'),
        sessionStore: FakeSessionStore(),
      );

  final Future<Object?> Function(OutboxEntry entry) handler;

  final List<OutboxEntry> sent = [];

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
    final entry = OutboxEntry(
      id: 'sent-${sent.length}',
      method: method,
      path: path,
      idempotencyKey: idempotencyKey ?? '',
      createdAt: DateTime.now().toUtc(),
    );
    sent.add(entry);
    return handler(entry);
  }
}

void main() {
  late MemoryOutboxStore store;

  ProviderContainer containerWith(FakeApiClient client) {
    store = MemoryOutboxStore();
    final container = ProviderContainer(
      overrides: [
        outboxStoreProvider.overrideWithValue(store),
        apiClientProvider.overrideWithValue(client),
      ],
    );
    addTearDown(container.dispose);
    return container;
  }

  Future<void> enqueueTwo(ProviderContainer container) async {
    final controller = container.read(outboxControllerProvider.notifier);
    await container.read(outboxControllerProvider.future);
    await controller.enqueue(
      method: 'POST',
      path: '/v1/threads/t/messages',
      body: {'body': 'one'},
    );
    await controller.enqueue(
      method: 'POST',
      path: '/v1/approvals/a/decision',
      body: {'decision': 'approve'},
    );
  }

  test('replays writes in order and removes each accepted write', () async {
    final client = FakeApiClient((entry) async => {'ok': true});
    final container = containerWith(client);
    await enqueueTwo(container);

    await container.read(outboxReplayProvider.notifier).replay();

    expect(client.sent.map((entry) => entry.path), [
      '/v1/threads/t/messages',
      '/v1/approvals/a/decision',
    ]);
    expect(
      client.sent.every((entry) => entry.idempotencyKey.isNotEmpty),
      isTrue,
    );
    expect(container.read(outboxControllerProvider).value, isEmpty);
    expect(container.read(outboxReplayProvider).lastFailure, isNull);
  });

  test('a network failure keeps the queue and records an attempt', () async {
    final client = FakeApiClient(
      (entry) async =>
          throw const ApiException(NetworkFailure(detail: 'offline')),
    );
    final container = containerWith(client);
    await enqueueTwo(container);

    await container.read(outboxReplayProvider.notifier).replay();

    final entries = container.read(outboxControllerProvider).value!;
    expect(entries, hasLength(2));
    expect(entries.first.attempts, 1);
    expect(client.sent, hasLength(1));
  });

  test(
    'a rejected write is removed and surfaced for its owning screen',
    () async {
      var calls = 0;
      final client = FakeApiClient((entry) async {
        calls++;
        if (calls == 1) {
          return {'ok': true};
        }
        throw const ApiException(
          ValidationFailure(
            detail: 'The approval has expired.',
            statusCode: 422,
          ),
        );
      });
      final container = containerWith(client);
      await enqueueTwo(container);

      await container.read(outboxReplayProvider.notifier).replay();

      expect(container.read(outboxControllerProvider).value, isEmpty);
      final failure = container.read(outboxReplayProvider).lastFailure;
      expect(failure, isNotNull);
      expect(failure!.failure, isA<ValidationFailure>());
      expect(failure.entry.path, '/v1/approvals/a/decision');
    },
  );
}
