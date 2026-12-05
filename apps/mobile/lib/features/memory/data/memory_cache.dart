import '../../../core/api/api_client.dart';
import '../../../core/storage/cache_store.dart';
import 'memory_models.dart';

/// The cached read Screen 17 shows while offline.
abstract class MemoryCache {
  Future<ShadowMemoryPage?> read();

  Future<void> write(ShadowMemoryPage page);
}

class PreferencesMemoryCache implements MemoryCache {
  const PreferencesMemoryCache(this._store);

  static const _key = 'memory.list.v1';

  final JsonCacheStore _store;

  @override
  Future<ShadowMemoryPage?> read() async {
    final cached = await _store.read(_key);
    if (cached == null) {
      return null;
    }
    try {
      return ShadowMemoryPage.fromJson(asObjectMap(cached.value));
    } catch (_) {
      // Only a contract-shaped snapshot is worth replaying; a corrupted value
      // falls back to the screen's declared empty state.
      return null;
    }
  }

  @override
  Future<void> write(ShadowMemoryPage page) =>
      _store.write(_key, page.toJson());
}
