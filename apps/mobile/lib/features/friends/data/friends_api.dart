import '../../../core/api/api_client.dart';
import '../../../core/api/api_failure.dart';
import '../../settings/data/voice_models.dart';
import 'friends_models.dart';

/// The Screen 9-11 slice of C-001: friendship rows, the consent and removal
/// controls Screen 9 owns, the groups policy scopes the Friends screen lists,
/// and the single-use invitations Screen 11 issues (FEAT-003, Flow 2, Flow 9).
///
/// Every call goes through [ApiClient], so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place. EVT-005-EVT-008 are
/// emitted by the gateway when these writes land; the client never re-dispatches
/// them, so one action is counted once (`docs/Umbra/analytics.md`).
class FriendsApi {
  const FriendsApi(this._client);

  final ApiClient _client;

  /// Lists the owner's friendships, optionally narrowed to one status
  /// (`GET /v1/friendships`, Screens 9 and 10). Pending and accepted rows share
  /// the list and are separated by `status`.
  Future<FriendshipPage> listFriendships({
    String? status,
    String? cursor,
    int limit = 100,
  }) async {
    final decoded = await _client.getJson(
      '/v1/friendships',
      query: {
        'limit': '$limit',
        'status': ?(status == null || status.isEmpty ? null : status),
        'cursor': ?(cursor == null || cursor.isEmpty ? null : cursor),
      },
    );
    return FriendshipPage.fromJson(decoded);
  }

  /// Lists the named groups the owner uses as policy scopes
  /// (`GET /v1/friend-groups`, Screens 9 and 25).
  Future<FriendGroupPage> listFriendGroups({
    String? cursor,
    int limit = 100,
  }) async {
    final decoded = await _client.getJson(
      '/v1/friend-groups',
      query: {
        'limit': '$limit',
        'cursor': ?(cursor == null || cursor.isEmpty ? null : cursor),
      },
    );
    return FriendGroupPage.fromJson(decoded);
  }

  /// Creates one named group (`POST /v1/friend-groups`, Screens 13 and 25).
  ///
  /// The server trims the name and rejects one that is empty or longer than
  /// 60 characters; the sheet validates the same bounds before sending
  /// (FEAT-005).
  Future<FriendGroupEntity> createFriendGroup(String name) async {
    final decoded = await _client.postJson(
      '/v1/friend-groups',
      body: {'name': name},
    );
    return FriendGroupEntity.fromJson(decoded);
  }

  /// Renames one group (`PATCH /v1/friend-groups/{groupId}`, Screen 26).
  Future<FriendGroupEntity> renameFriendGroup(
    String groupId,
    String name,
  ) async {
    final decoded = await _client.patchJson(
      _groupPath(groupId),
      body: {'name': name},
    );
    return FriendGroupEntity.fromJson(decoded);
  }

  /// Deletes one group and its memberships
  /// (`DELETE /v1/friend-groups/{groupId}`, Screen 26).
  ///
  /// C-001 refuses the delete with a 409 while a policy rule still scopes to
  /// the group; the editor keeps the dialog open and surfaces the failure.
  Future<void> deleteFriendGroup(String groupId) =>
      _client.delete(_groupPath(groupId));

  /// Lists one group's memberships
  /// (`GET /v1/friend-groups/{groupId}/members`, Screens 9, 25, and 26).
  Future<FriendGroupMemberPage> listFriendGroupMembers(
    String groupId, {
    String? cursor,
    int limit = 100,
  }) async {
    final decoded = await _client.getJson(
      '${_groupPath(groupId)}/members',
      query: {
        'limit': '$limit',
        'cursor': ?(cursor == null || cursor.isEmpty ? null : cursor),
      },
    );
    return FriendGroupMemberPage.fromJson(decoded);
  }

  /// Reads every membership of one group, following C-001's cursor so a
  /// member count is exact beyond one page (Screens 9, 25, and 26).
  Future<FriendGroupMemberPage> listAllFriendGroupMembers(
    String groupId, {
    int pageSize = 100,
  }) async {
    final items = <FriendGroupMemberEntity>[];
    String? cursor;
    while (true) {
      final page = await listFriendGroupMembers(
        groupId,
        cursor: cursor,
        limit: pageSize,
      );
      items.addAll(page.items);
      final next = page.nextCursor;
      if (next == null || next.isEmpty || page.items.isEmpty) {
        break;
      }
      cursor = next;
    }
    return FriendGroupMemberPage(items: items, nextCursor: null);
  }

  /// Adds one person to a group
  /// (`POST /v1/friend-groups/{groupId}/members`, Screen 26).
  Future<FriendGroupMemberEntity> addFriendGroupMember(
    String groupId,
    String userId,
  ) async {
    final decoded = await _client.postJson(
      '${_groupPath(groupId)}/members',
      body: {'userId': userId},
    );
    return FriendGroupMemberEntity.fromJson(decoded);
  }

  /// Removes one person from a group
  /// (`DELETE /v1/friend-groups/{groupId}/members/{userId}`, Screen 26).
  Future<void> removeFriendGroupMember(String groupId, String userId) => _client
      .delete('${_groupPath(groupId)}/members/${Uri.encodeComponent(userId)}');

  String _groupPath(String groupId) =>
      '/v1/friend-groups/${Uri.encodeComponent(groupId)}';

  /// Stores the addressee's decision on a pending request
  /// (`POST /v1/friendships/{friendshipId}/decision`, Screen 10).
  ///
  /// An acceptance carries the chosen consent scope; a decline carries no
  /// reason, so the requester sees only that the request closed (FEAT-003).
  Future<FriendshipEntity> decideFriendship(
    String friendshipId, {
    required String status,
    String? shadowConsent,
  }) async {
    final decoded = await _client.postJson(
      _decisionPath(friendshipId),
      body: {'status': status, 'shadowConsent': ?shadowConsent},
    );
    return FriendshipEntity.fromJson(decoded);
  }

  /// Changes the shadow-consent scope on an accepted friendship
  /// (`PATCH /v1/friendships/{friendshipId}`, Screen 9; FEAT-003).
  ///
  /// Only the owner who granted consent may change it; the server rejects the
  /// other side. Setting `none` withdraws contact and closes the open thread.
  Future<FriendshipEntity> updateConsent(
    String friendshipId, {
    required String shadowConsent,
  }) async {
    final decoded = await _client.patchJson(
      _friendshipPath(friendshipId),
      body: {'shadowConsent': shadowConsent},
    );
    return FriendshipEntity.fromJson(decoded);
  }

  /// Removes the friendship and closes every open thread
  /// (`DELETE /v1/friendships/{friendshipId}`, Screen 9; FEAT-003, Flow 9).
  ///
  /// Either owner may remove; the server sends no notification and keeps the
  /// former threads readable. EVT-037 is emitted once the write lands.
  Future<void> revokeFriendship(String friendshipId) =>
      _client.delete(_friendshipPath(friendshipId));

  /// Reads the owner's shadow voice (`GET /v1/shadows/me`, FEAT-013).
  ///
  /// The Friend voice sheet's Inherit state shows these values before any
  /// override exists, so the owner compares against the saved shadow voice.
  Future<VoiceSettings> getShadowVoice() async {
    final decoded = await _client.getJson('/v1/shadows/me');
    try {
      return VoiceSettings.fromJson(decoded);
    } on FormatException catch (error) {
      throw ApiException(MalformedResponseFailure(detail: error.message));
    }
  }

  /// Asks for one generated sample reply in the selected voice
  /// (`POST /v1/shadows/me/preview`, FEAT-013).
  ///
  /// C-001 revision 18 carries all four choices, so the preview follows the
  /// unsaved selection in the friend sheet.
  Future<VoicePreview> previewVoice(VoiceSettings voice) async {
    final decoded = await _client.postJson(
      '/v1/shadows/me/preview',
      body: voice.toJson(),
    );
    try {
      return VoicePreview.fromJson(decoded);
    } on FormatException catch (error) {
      throw ApiException(MalformedResponseFailure(detail: error.message));
    }
  }

  /// Reads the caller's override for one friendship
  /// (`GET /v1/friendships/{friendshipId}/voice`, Screen 9).
  ///
  /// C-001 answers 404 when the caller has no override, which is the sheet's
  /// Inherit state; every other failure is rethrown as its typed failure.
  Future<FriendshipVoiceEntity?> getFriendshipVoice(String friendshipId) async {
    try {
      final decoded = await _client.getJson(_voicePath(friendshipId));
      return _parseVoice(decoded);
    } on ApiException catch (error) {
      if (error.failure is NotFoundFailure) {
        return null;
      }
      rethrow;
    }
  }

  /// Creates or replaces the caller's override
  /// (`PUT /v1/friendships/{friendshipId}/voice`, Screen 9).
  ///
  /// All four fields travel together, so the override either applies every
  /// choice or changes nothing.
  Future<FriendshipVoiceEntity> putFriendshipVoice(
    String friendshipId,
    VoiceSettings voice,
  ) async {
    final decoded = await _client.send(
      method: 'PUT',
      path: _voicePath(friendshipId),
      body: voice.toPutJson(),
    );
    return _parseVoice(asObjectMap(decoded));
  }

  /// Removes the caller's override so later replies use the shadow voice
  /// (`DELETE /v1/friendships/{friendshipId}/voice`, Screen 9).
  Future<void> deleteFriendshipVoice(String friendshipId) =>
      _client.delete(_voicePath(friendshipId));

  /// Lists the owner's invitations newest first (`GET /v1/invites`, Screen 11).
  Future<InvitePage> listInvites({
    String? status,
    String? cursor,
    int limit = 100,
  }) async {
    final decoded = await _client.getJson(
      '/v1/invites',
      query: {
        'limit': '$limit',
        'status': ?(status == null || status.isEmpty ? null : status),
        'cursor': ?(cursor == null || cursor.isEmpty ? null : cursor),
      },
    );
    return InvitePage.fromJson(decoded);
  }

  /// Issues a single-use invitation that expires seven days after creation
  /// (`POST /v1/invites`, Screen 11).
  ///
  /// [invitedEmail] sends the invitation by email instead of leaving the owner
  /// to share the link. The plaintext token in the response is transport-only
  /// and stays in memory; it is never persisted or logged.
  Future<InviteLinkEntity> createInvite({String? invitedEmail}) async {
    final decoded = await _client.postJson(
      '/v1/invites',
      body: invitedEmail == null ? null : {'invitedEmail': invitedEmail},
    );
    return InviteLinkEntity.fromJson(decoded);
  }

  /// Lists the owner's own blocks so each friend row can tell a block the
  /// viewer placed from one placed on them (`GET /v1/blocks`; FEAT-010).
  Future<BlockPage> listBlocks({String? cursor, int limit = 100}) async {
    final decoded = await _client.getJson(
      '/v1/blocks',
      query: {
        'limit': '$limit',
        'cursor': ?(cursor == null || cursor.isEmpty ? null : cursor),
      },
    );
    return BlockPage.fromJson(decoded);
  }

  /// Blocks one person; the block supersedes consent and closes any open
  /// thread (`POST /v1/blocks`; Screen 9 Block confirmation, FEAT-010).
  Future<BlockEntity> createBlock(String blockedUserId) async {
    final decoded = await _client.postJson(
      '/v1/blocks',
      body: {'blockedUserId': blockedUserId},
    );
    return BlockEntity.fromJson(decoded);
  }

  /// Removes one block; consent stays none until it is granted again
  /// (`DELETE /v1/blocks/{blockId}`; FEAT-010).
  Future<void> deleteBlock(String blockId) =>
      _client.delete('/v1/blocks/${Uri.encodeComponent(blockId)}');

  FriendshipVoiceEntity _parseVoice(Map<String, Object?> decoded) {
    try {
      return FriendshipVoiceEntity.fromJson(decoded);
    } on FormatException catch (error) {
      throw ApiException(MalformedResponseFailure(detail: error.message));
    }
  }

  String _voicePath(String friendshipId) =>
      '${_friendshipPath(friendshipId)}/voice';

  String _friendshipPath(String friendshipId) =>
      '/v1/friendships/${Uri.encodeComponent(friendshipId)}';

  String _decisionPath(String friendshipId) =>
      '/v1/friendships/${Uri.encodeComponent(friendshipId)}/decision';
}
