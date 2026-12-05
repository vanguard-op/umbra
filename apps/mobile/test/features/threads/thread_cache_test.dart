import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/storage/cache_store.dart';
import 'package:umbra/features/threads/data/thread_cache.dart';
import 'package:umbra/features/threads/data/thread_models.dart';

import 'support/thread_fakes.dart';

class _MemoryJsonCacheStore implements JsonCacheStore {
  final Map<String, CachedValue> values = {};

  @override
  Future<CachedValue?> read(String key) async => values[key];

  @override
  Future<void> write(String key, Object? value) async {
    // Preferences persist JSON, so the fake decodes the same wire shape.
    values[key] = CachedValue(
      value: jsonDecode(jsonEncode(value)),
      storedAt: DateTime.now(),
    );
  }

  @override
  Future<void> remove(String key) async {
    values.remove(key);
  }

  @override
  Future<void> clear() async {
    values.clear();
  }
}

void main() {
  test(
    'round-trips the thread header, history, approval, and consent',
    () async {
      final store = _MemoryJsonCacheStore();
      final cache = PreferencesThreadCache(store);
      final approval = threadApproval();

      await cache.write(
        'thread-1',
        ThreadSnapshot(
          detail: threadDetail(),
          messages: [
            threadItem(
              message: threadMessage(id: 'held', status: 'held'),
              hold: threadHold(messageId: 'held'),
            ),
          ],
          approval: approval,
          friendship: threadFriendship(),
        ),
      );

      final restored = await cache.read('thread-1');

      expect(restored, isNotNull);
      expect(restored!.detail.thread.id, 'thread-1');
      expect(restored.detail.users, hasLength(2));
      expect(restored.messages.single.message.status, 'held');
      expect(restored.messages.single.hold?.category, 'self_harm');
      expect(restored.approval?.action.costCents, 1250);
      expect(restored.friendship?.shadowConsent, 'persistent');
    },
  );

  test('a cache miss returns null instead of an invented thread', () async {
    final cache = PreferencesThreadCache(_MemoryJsonCacheStore());

    expect(await cache.read('missing'), isNull);
  });

  test('a corrupted snapshot falls back to the error state', () async {
    final store = _MemoryJsonCacheStore();
    await store.write('thread.v1.thread-1', {'detail': 'not a thread'});
    final cache = PreferencesThreadCache(store);

    expect(await cache.read('thread-1'), isNull);
  });
}
