import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import '../storage/outbox_store.dart';
import 'offline_providers.dart';

/// The ordered queue of owner writes waiting for a connection.
///
/// Enqueue never drops a write; replay removes it only after the API accepts
/// it or rejects it as a non-retryable client failure (mobile area rules).
class OutboxController extends AsyncNotifier<List<OutboxEntry>> {
  static const _uuid = Uuid();

  @override
  Future<List<OutboxEntry>> build() async {
    return ref.watch(outboxStoreProvider).read();
  }

  Future<List<OutboxEntry>> _current() async =>
      state.value ?? await ref.read(outboxStoreProvider).read();

  Future<OutboxEntry> enqueue({
    required String method,
    required String path,
    Object? body,
    String? idempotencyKey,
  }) async {
    final entry = OutboxEntry(
      id: _uuid.v4(),
      method: method,
      path: path,
      body: body == null ? null : jsonEncode(body),
      idempotencyKey: idempotencyKey ?? _uuid.v4(),
      createdAt: DateTime.now().toUtc(),
    );
    final entries = [...await _current(), entry];
    await _persist(entries);
    state = AsyncData(entries);
    return entry;
  }

  Future<void> remove(String id) async {
    final entries = (await _current())
        .where((entry) => entry.id != id)
        .toList();
    await _persist(entries);
    state = AsyncData(entries);
  }

  Future<void> recordAttempt(String id) async {
    final entries = [
      for (final entry in await _current())
        if (entry.id == id)
          entry.copyWith(attempts: entry.attempts + 1)
        else
          entry,
    ];
    await _persist(entries);
    state = AsyncData(entries);
  }

  Future<void> _persist(List<OutboxEntry> entries) =>
      ref.read(outboxStoreProvider).write(entries);
}
