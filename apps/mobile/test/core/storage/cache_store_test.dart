import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shared_preferences_platform_interface/in_memory_shared_preferences_async.dart';
import 'package:shared_preferences_platform_interface/shared_preferences_async_platform_interface.dart';
import 'package:umbra/core/storage/cache_store.dart';
import 'package:umbra/core/storage/outbox_store.dart';

void main() {
  setUp(() {
    SharedPreferencesAsyncPlatform.instance =
        InMemorySharedPreferencesAsync.empty();
  });

  test('caches and reads a JSON snapshot with its stored time', () async {
    final store = SharedPreferencesJsonCacheStore();
    await store.write('home', {'threads': 2});

    final cached = await store.read('home');

    expect(cached, isNotNull);
    expect(cached!.value, {'threads': 2});
    expect(cached.isStale(const Duration(hours: 1)), isFalse);
    expect(cached.isStale(Duration.zero), isTrue);
  });

  test('missing and corrupt entries read as null', () async {
    final store = SharedPreferencesJsonCacheStore();
    expect(await store.read('missing'), isNull);

    await store.write('bad', 'value');
    final SharedPreferencesAsync preferences = SharedPreferencesAsync();
    await preferences.setString('umbra.cache.bad', 'not-json');
    expect(await store.read('bad'), isNull);
  });

  test('clear removes only cache keys', () async {
    final store = SharedPreferencesJsonCacheStore();
    await store.write('home', 1);
    await store.write('friends', 2);
    await store.clear();

    expect(await store.read('home'), isNull);
    expect(await store.read('friends'), isNull);
  });

  test('outbox keeps queued writes in order across a reload', () async {
    final store = SharedPreferencesOutboxStore();
    final first = OutboxEntry(
      id: 'one',
      method: 'POST',
      path: '/v1/threads/t/messages',
      body: '{"body":"hello"}',
      idempotencyKey: 'idem-1',
      createdAt: DateTime.utc(2027, 1, 11, 9),
    );
    final second = OutboxEntry(
      id: 'two',
      method: 'POST',
      path: '/v1/approvals/a/decision',
      idempotencyKey: 'idem-2',
      createdAt: DateTime.utc(2027, 1, 11, 10),
      attempts: 1,
    );

    await store.write([first, second]);
    final restored = await store.read();

    expect(restored.map((entry) => entry.id), ['one', 'two']);
    expect(restored.first.body, '{"body":"hello"}');
    expect(restored.last.attempts, 1);

    await store.write(const []);
    expect(await store.read(), isEmpty);
  });
}
