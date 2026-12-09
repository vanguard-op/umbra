import '../../../core/api/api_client.dart';
import '../../../core/storage/cache_store.dart';
import '../../memory/data/memory_models.dart';
import 'digest_models.dart';
import 'home_models.dart';

/// The cached reads Screens 6, 7, and 27 show while offline.
///
/// Home and Conversations read the same thread list, so both share one cache
/// key; the approvals page backs the Home decision card, the latest digest
/// backs the digest card, and the screen snapshot backs Screen 27's Offline
/// state. A cache miss returns null and the screen renders its declared empty
/// state instead of a stale copy. The cache never holds credentials or message
/// text beyond the last loaded summary the Offline states name.
abstract class HomeCache {
  Future<ThreadPage?> readThreads();

  Future<void> writeThreads(ThreadPage page);

  Future<ApprovalPage?> readApprovals();

  Future<void> writeApprovals(ApprovalPage page);

  Future<LatestDigestSnapshot?> readLatestDigest();

  Future<void> writeLatestDigest(LatestDigestSnapshot snapshot);

  Future<DigestScreenSnapshot?> readDigestScreen();

  Future<void> writeDigestScreen(DigestScreenSnapshot snapshot);

  Future<HomeShadow?> readShadow();

  Future<void> writeShadow(HomeShadow shadow);

  Future<ShadowMemoryPage?> readMemories();

  Future<void> writeMemories(ShadowMemoryPage page);

  Future<List<HomeThreadProposal>?> readThreadProposals();

  Future<void> writeThreadProposals(List<HomeThreadProposal> proposals);
}

class PreferencesHomeCache implements HomeCache {
  const PreferencesHomeCache(this._store);

  static const _threadsKey = 'home.threads.v1';
  static const _approvalsKey = 'home.approvals.v1';
  static const _latestDigestKey = 'home.digest.latest.v1';
  static const _digestScreenKey = 'home.digest.screen.v1';
  static const _shadowKey = 'home.shadow.v1';
  static const _memoriesKey = 'home.memories.v1';
  static const _proposalsKey = 'home.thread_proposals.v1';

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
  Future<LatestDigestSnapshot?> readLatestDigest() async => _decode(
    await _store.read(_latestDigestKey),
    LatestDigestSnapshot.fromJson,
  );

  @override
  Future<void> writeLatestDigest(LatestDigestSnapshot snapshot) =>
      _store.write(_latestDigestKey, snapshot.toJson());

  @override
  Future<DigestScreenSnapshot?> readDigestScreen() async => _decode(
    await _store.read(_digestScreenKey),
    DigestScreenSnapshot.fromJson,
  );

  @override
  Future<void> writeDigestScreen(DigestScreenSnapshot snapshot) =>
      _store.write(_digestScreenKey, snapshot.toJson());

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

  @override
  Future<List<HomeThreadProposal>?> readThreadProposals() async {
    final cached = await _store.read(_proposalsKey);
    if (cached == null || cached.value is! List) {
      return null;
    }
    try {
      return [
        for (final item in cached.value as List)
          HomeThreadProposal.fromJson(asObjectMap(item)),
      ];
    } catch (_) {
      return null;
    }
  }

  @override
  Future<void> writeThreadProposals(List<HomeThreadProposal> proposals) =>
      _store.write(_proposalsKey, [
        for (final proposal in proposals) proposal.toJson(),
      ]);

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
