import '../../../core/api/api_client.dart';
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
  /// (`GET /v1/friend-groups`, Screen 9).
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

  String _friendshipPath(String friendshipId) =>
      '/v1/friendships/${Uri.encodeComponent(friendshipId)}';

  String _decisionPath(String friendshipId) =>
      '/v1/friendships/${Uri.encodeComponent(friendshipId)}/decision';
}
