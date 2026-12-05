import '../../../core/api/api_client.dart';
import '../../../core/storage/cache_store.dart';
import 'policy_models.dart';

/// The cached reads Screens 12 and 13 show while offline.
///
/// Rules and scope names keep separate keys so a failed social-graph read does
/// not discard the cached rules. A cache miss returns null and the screen
/// renders its declared state instead of a stale copy.
abstract class PolicyCache {
  Future<PolicyRulePage?> readRules();

  Future<void> writeRules(PolicyRulePage page);

  Future<PolicyScopes?> readScopes();

  Future<void> writeScopes(PolicyScopes scopes);
}

class PreferencesPolicyCache implements PolicyCache {
  const PreferencesPolicyCache(this._store);

  static const _rulesKey = 'policy.rules.v1';
  static const _scopesKey = 'policy.scopes.v1';

  final JsonCacheStore _store;

  @override
  Future<PolicyRulePage?> readRules() async =>
      _decode(await _store.read(_rulesKey), PolicyRulePage.fromJson);

  @override
  Future<void> writeRules(PolicyRulePage page) =>
      _store.write(_rulesKey, page.toJson());

  @override
  Future<PolicyScopes?> readScopes() async {
    final cached = await _store.read(_scopesKey);
    if (cached == null) {
      return null;
    }
    try {
      return PolicyScopes.fromJson(asObjectMap(cached.value));
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> writeScopes(PolicyScopes scopes) =>
      _store.write(_scopesKey, scopes.toJson());

  T? _decode<T>(
    CachedValue? cached,
    T Function(Map<String, Object?> json) decode,
  ) {
    if (cached == null) {
      return null;
    }
    try {
      return decode(asObjectMap(cached.value));
    } catch (_) {
      // Only a contract-shaped snapshot is worth replaying; a corrupted value
      // falls back to the screen's declared empty state.
      return null;
    }
  }
}
