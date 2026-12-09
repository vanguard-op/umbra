import '../../../core/api/api_client.dart';
import '../../../core/storage/cache_store.dart';
import 'friends_models.dart';

/// The cached reads Screens 9-11 show while offline.
///
/// The Offline states name the cached list, the pending request, and the
/// invitation history, so each page keeps its own key. A cache miss returns
/// null and the screen renders its declared empty state instead of a stale
/// copy. The cache never holds a plaintext invite token; only the Invite
/// projection the owner already sees.
abstract class FriendsCache {
  Future<FriendshipPage?> readFriendships(String status);

  Future<void> writeFriendships(String status, FriendshipPage page);

  Future<FriendGroupPage?> readGroups();

  Future<void> writeGroups(FriendGroupPage page);

  Future<FriendGroupMemberPage?> readGroupMembers(String groupId);

  Future<void> writeGroupMembers(String groupId, FriendGroupMemberPage page);

  Future<void> deleteGroupMembers(String groupId);

  Future<BlockPage?> readBlocks();

  Future<void> writeBlocks(BlockPage page);

  Future<InvitePage?> readInvites();

  Future<void> writeInvites(InvitePage page);
}

class PreferencesFriendsCache implements FriendsCache {
  const PreferencesFriendsCache(this._store);

  static const _friendshipsPrefix = 'friends.friendships.v1.';
  static const _groupsKey = 'friends.groups.v1';
  static const _groupMembersPrefix = 'friends.group-members.v1.';
  static const _blocksKey = 'friends.blocks.v1';
  static const _invitesKey = 'friends.invites.v1';

  final JsonCacheStore _store;

  @override
  Future<FriendshipPage?> readFriendships(String status) async => _decode(
    await _store.read('$_friendshipsPrefix$status'),
    FriendshipPage.fromJson,
  );

  @override
  Future<void> writeFriendships(String status, FriendshipPage page) =>
      _store.write('$_friendshipsPrefix$status', page.toJson());

  @override
  Future<FriendGroupPage?> readGroups() async =>
      _decode(await _store.read(_groupsKey), FriendGroupPage.fromJson);

  @override
  Future<void> writeGroups(FriendGroupPage page) =>
      _store.write(_groupsKey, page.toJson());

  @override
  Future<FriendGroupMemberPage?> readGroupMembers(String groupId) async =>
      _decode(
        await _store.read('$_groupMembersPrefix$groupId'),
        FriendGroupMemberPage.fromJson,
      );

  @override
  Future<void> writeGroupMembers(String groupId, FriendGroupMemberPage page) =>
      _store.write('$_groupMembersPrefix$groupId', page.toJson());

  @override
  Future<void> deleteGroupMembers(String groupId) =>
      _store.remove('$_groupMembersPrefix$groupId');

  @override
  Future<BlockPage?> readBlocks() async =>
      _decode(await _store.read(_blocksKey), BlockPage.fromJson);

  @override
  Future<void> writeBlocks(BlockPage page) =>
      _store.write(_blocksKey, page.toJson());

  @override
  Future<InvitePage?> readInvites() async =>
      _decode(await _store.read(_invitesKey), InvitePage.fromJson);

  @override
  Future<void> writeInvites(InvitePage page) =>
      _store.write(_invitesKey, page.toJson());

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
