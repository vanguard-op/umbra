import '../../../core/api/api_client.dart';
import '../../../core/storage/cache_store.dart';
import '../../settings/data/voice_models.dart';
import 'thread_models.dart';

/// The cached read a thread renders while offline (Screen 8 Offline state).
///
/// The snapshot is the thread header, its last loaded message page, the
/// attached approval, and the friendship consent. A cache miss returns null so
/// the screen shows its error-with-retry state instead of an invented thread.
abstract class ThreadCache {
  Future<ThreadSnapshot?> read(String threadId);

  Future<void> write(String threadId, ThreadSnapshot snapshot);
}

class PreferencesThreadCache implements ThreadCache {
  const PreferencesThreadCache(this._store);

  static const _prefix = 'thread.v1.';

  final JsonCacheStore _store;

  @override
  Future<ThreadSnapshot?> read(String threadId) async {
    final cached = await _store.read('$_prefix$threadId');
    if (cached == null || cached.value is! Map) {
      return null;
    }
    try {
      final value = asObjectMap(cached.value);
      final detail = ThreadDetailEntity.fromJson(asObjectMap(value['detail']));
      final messages = [
        for (final item in asObjectList(value['messages']))
          ThreadMessageItem.fromJson(asObjectMap(item)),
      ];
      final approval = value['approval'] == null
          ? null
          : ThreadApprovalListItem.fromJson(asObjectMap(value['approval']));
      final friendship = value['friendship'] == null
          ? null
          : ThreadFriendship.fromJson(asObjectMap(value['friendship']));
      final voiceOverride = value['voiceOverride'] == null
          ? null
          : VoiceSettings.fromJson(asObjectMap(value['voiceOverride']));
      final block = value['block'] == null
          ? null
          : ThreadBlockEntity.fromJson(asObjectMap(value['block']));
      final report = value['report'] == null
          ? null
          : ThreadReportEntity.fromJson(asObjectMap(value['report']));
      final rawProposals = value['proposals'];
      final proposals = rawProposals == null
          ? const <ThreadProposalCardEntity>[]
          : [
              for (final item in asObjectList(rawProposals))
                ThreadProposalCardEntity.fromJson(asObjectMap(item)),
            ];
      final rawApprovals = value['spawnedApprovals'];
      final spawnedApprovals = rawApprovals == null
          ? const <ThreadApprovalListItem>[]
          : [
              for (final item in asObjectList(rawApprovals))
                ThreadApprovalListItem.fromJson(asObjectMap(item)),
            ];
      return ThreadSnapshot(
        detail: detail,
        messages: messages,
        approval: approval,
        friendship: friendship,
        voiceOverride: voiceOverride,
        block: block,
        report: report,
        proposals: proposals,
        spawnedApprovals: spawnedApprovals,
      );
    } catch (_) {
      // A snapshot that no longer matches the contract is not worth replaying.
      return null;
    }
  }

  @override
  Future<void> write(String threadId, ThreadSnapshot snapshot) =>
      _store.write('$_prefix$threadId', snapshot.toJson());
}
