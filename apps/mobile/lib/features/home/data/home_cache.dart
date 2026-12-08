import '../../../core/api/api_client.dart';
import '../../../core/storage/cache_store.dart';
import '../../memory/data/memory_models.dart';
import 'home_models.dart';

/// The cached reads Screens 6 and 7 show while offline.
///
/// Home and Conversations read the same thread list, so both share one cache
/// key; the approvals page backs the Home decision card, and the digest
/// preference backs the digest schedule card. A cache miss returns null and
/// the screen renders its declared empty state instead of a stale copy. The
/// cache never holds credentials or message text beyond the last loaded
/// summary the Offline states name.
abstract class HomeCache {
  Future<ThreadPage?> readThreads();

  Future<void> writeThreads(ThreadPage page);

  Future<ApprovalPage?> readApprovals();

  Future<void> writeApprovals(ApprovalPage page);

  Future<ActionPage?> readActions();

  Future<void> writeActions(ActionPage page);

  Future<HomeDigestPreference?> readDigest();

  Future<void> writeDigest(HomeDigestPreference preference);

  Future<HomeShadow?> readShadow();

  Future<void> writeShadow(HomeShadow shadow);

  Future<ShadowMemoryPage?> readMemories();

  Future<void> writeMemories(ShadowMemoryPage page);
}

class PreferencesHomeCache implements HomeCache {
  const PreferencesHomeCache(this._store);

  static const _threadsKey = 'home.threads.v1';
  static const _approvalsKey = 'home.approvals.v1';
  static const _actionsKey = 'home.actions.v1';
  static const _digestKey = 'home.digest.v1';
  static const _shadowKey = 'home.shadow.v1';
  static const _memoriesKey = 'home.memories.v1';

  final JsonCacheStore _store;

  @override
  Future<ThreadPage?> readThreads() async =>
      _decode(await _store.read(_threadsKey), ThreadPage.fromJson);

  @override
  Future<void> writeThreads(ThreadPage page) =>
      _store.write(_threadsKey, page.toJson());

  @override
  Future<ApprovalPage?> readApprovals() async =>
      _decode(await _store.read(_approvalsKey), ApprovalPage.fromJson);

  @override
  Future<void> writeApprovals(ApprovalPage page) =>
      _store.write(_approvalsKey, page.toJson());

  @override
  Future<ActionPage?> readActions() async =>
      _decode(await _store.read(_actionsKey), ActionPage.fromJson);

  @override
  Future<void> writeActions(ActionPage page) =>
      _store.write(_actionsKey, page.toJson());

  @override
  Future<HomeDigestPreference?> readDigest() async =>
      _decode(await _store.read(_digestKey), HomeDigestPreference.fromJson);

  @override
  Future<void> writeDigest(HomeDigestPreference preference) =>
      _store.write(_digestKey, preference.toJson());

  @override
  Future<HomeShadow?> readShadow() async =>
      _decode(await _store.read(_shadowKey), HomeShadow.fromJson);

  @override
  Future<void> writeShadow(HomeShadow shadow) =>
      _store.write(_shadowKey, shadow.toJson());

  @override
  Future<ShadowMemoryPage?> readMemories() async =>
      _decode(await _store.read(_memoriesKey), ShadowMemoryPage.fromJson);

  @override
  Future<void> writeMemories(ShadowMemoryPage page) =>
      _store.write(_memoriesKey, page.toJson());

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
      // A contract-shaped value is the only thing worth replaying; a corrupted
      // snapshot falls back to the declared empty state.
      return null;
    }
  }
}
