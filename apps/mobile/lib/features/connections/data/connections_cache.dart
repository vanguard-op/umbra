import '../../../core/api/api_client.dart';
import '../../../core/storage/cache_store.dart';
import 'connections_models.dart';

/// The cached grant list Screen 14 shows while offline.
///
/// A cache miss returns null and the screen renders its declared empty state
/// rather than a stale copy. The consent URL is transport-only and is never
/// written here.
abstract class ConnectionsCache {
  Future<List<ConnectionView>?> readConnections();

  Future<void> writeConnections(List<ConnectionView> connections);
}

class PreferencesConnectionsCache implements ConnectionsCache {
  const PreferencesConnectionsCache(this._store);

  static const _connectionsKey = 'connections.grants.v1';

  final JsonCacheStore _store;

  @override
  Future<List<ConnectionView>?> readConnections() async {
    final cached = await _store.read(_connectionsKey);
    if (cached == null) {
      return null;
    }
    try {
      final decoded = asObjectList(cached.value);
      return [
        for (final item in decoded)
          ConnectionView.fromJson(asObjectMap(item)),
      ];
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> writeConnections(List<ConnectionView> connections) => _store
      .write(_connectionsKey, [
        for (final connection in connections) connection.toJson(),
      ]);
}
