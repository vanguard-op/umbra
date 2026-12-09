import '../../../core/api/api_client.dart';
import '../../../core/api/api_failure.dart';
import '../../settings/data/voice_models.dart';
import 'thread_models.dart';

/// The Screen 8 slice of C-001: the thread header, its paged history, the
/// approval attached to it, the friendship that carries consent, and the
/// report a recipient files (FEAT-004, FEAT-009, FEAT-010, FEAT-011).
///
/// Every call goes through [ApiClient] so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place.
class ThreadApi {
  const ThreadApi(this._client);

  final ApiClient _client;

  /// Reads one thread with its participant and header projections
  /// (`GET /v1/threads/{threadId}`).
  Future<ThreadDetailEntity> getThread(String threadId) async {
    final decoded = await _client.getJson(_threadPath(threadId));
    return ThreadDetailEntity.fromJson(decoded);
  }

  /// Reads the newest page of the thread history
  /// (`GET /v1/threads/{threadId}/messages`). Each item pairs a message with
  /// its safety hold, so held and blocked messages render with their case
  /// detail (C-001 revision 8, FEAT-011).
  Future<ThreadMessagePage> listMessages(
    String threadId, {
    String? cursor,
    int limit = 50,
  }) async {
    final decoded = await _client.getJson(
      '${_threadPath(threadId)}/messages',
      query: {
        'limit': '$limit',
        'cursor': ?(cursor == null || cursor.isEmpty ? null : cursor),
      },
    );
    return ThreadMessagePage.fromJson(decoded);
  }

  /// Sends the owner's message with the idempotency key an offline replay
  /// reuses (`POST /v1/threads/{threadId}/messages`).
  Future<ThreadMessageItem> sendMessage(
    String threadId, {
    required String body,
    required String idempotencyKey,
  }) async {
    final decoded = await _client.postJson(
      '${_threadPath(threadId)}/messages',
      body: {'body': body},
      idempotencyKey: idempotencyKey,
    );
    return ThreadMessageItem.fromJson(decoded);
  }

  /// Pauses, resumes, or closes a thread (`PATCH /v1/threads/{threadId}`).
  Future<ThreadEntity> updateThread(
    String threadId, {
    String? status,
    String? disclosureState,
  }) async {
    final decoded = await _client.patchJson(
      _threadPath(threadId),
      body: {'status': ?status, 'disclosureState': ?disclosureState},
    );
    return ThreadEntity.fromJson(decoded);
  }

  /// Records the owner's takeover and stops the shadow from sending
  /// (`POST /v1/threads/{threadId}/takeover`).
  Future<ThreadDetailEntity> takeOver(String threadId) async {
    final decoded = await _client.postJson('${_threadPath(threadId)}/takeover');
    return ThreadDetailEntity.fromJson(decoded);
  }

  /// Edits a thread proposal's draft while the owner still has to decide
  /// (`PATCH /v1/thread-proposals/{threadProposalId}`; C-001 revision 21).
  Future<ThreadProposalEntity> updateThreadProposal(
    String proposalId, {
    required String draftBody,
  }) async {
    final decoded = await _client.patchJson(
      _proposalPath(proposalId),
      body: {'draftBody': draftBody},
    );
    return ThreadProposalEntity.fromJson(decoded);
  }

  /// Opens the proposed friend thread with the draft as its first message
  /// (`POST /v1/thread-proposals/{threadProposalId}/send`; Screen 8 Send
  /// proposal, Flow 12). A refused send opens nothing.
  Future<ThreadProposalSendResult> sendThreadProposal(
    String proposalId,
  ) async {
    final decoded = await _client.postJson('${_proposalPath(proposalId)}/send');
    return ThreadProposalSendResult.fromJson(decoded);
  }

  /// Cancels a waiting proposal without opening a thread
  /// (`POST /v1/thread-proposals/{threadProposalId}/cancel`; Screen 8 Cancel
  /// proposal).
  Future<ThreadProposalEntity> cancelThreadProposal(
    String proposalId,
  ) async {
    final decoded = await _client.postJson(
      '${_proposalPath(proposalId)}/cancel',
    );
    return ThreadProposalEntity.fromJson(decoded);
  }

  /// Lists the owner's approvals so the sheet can show the one attached to
  /// this thread (`GET /v1/approvals`).
  Future<ThreadApprovalPage> listApprovals({
    String status = 'pending',
    int limit = 100,
  }) async {
    final decoded = await _client.getJson(
      '/v1/approvals',
      query: {'status': status, 'limit': '$limit'},
    );
    return ThreadApprovalPage.fromJson(decoded);
  }

  /// Records an approval decision, carrying the owner's edits for an approved
  /// action (`POST /v1/approvals/{approvalId}/decision`; C-001 revision 5).
  Future<ThreadApprovalDecision> decideApproval(
    String approvalId, {
    required String status,
    ApprovalActionEdits? edits,
    String? note,
    required String idempotencyKey,
  }) async {
    final decoded = await _client.postJson(
      '/v1/approvals/${Uri.encodeComponent(approvalId)}/decision',
      body: {
        'status': status,
        'edits': ?edits?.toJson(),
        'note': ?(note == null || note.isEmpty ? null : note),
      },
      idempotencyKey: idempotencyKey,
    );
    return ThreadApprovalDecision.fromJson(decoded);
  }

  /// Lists the caller's friendships with every status, so the screen can tell
  /// an accepted friend from a blocked, revoked, or consent-none one and find
  /// the friendship behind this thread (`GET /v1/friendships`; FEAT-003,
  /// FEAT-009, FEAT-010).
  Future<ThreadFriendshipPage> listFriendships({
    String? status,
    int limit = 100,
  }) async {
    final decoded = await _client.getJson(
      '/v1/friendships',
      query: {'limit': '$limit', 'status': ?status},
    );
    return ThreadFriendshipPage.fromJson(decoded);
  }

  /// Reads the caller's voice override for the friendship behind this thread
  /// (`GET /v1/friendships/{friendshipId}/voice`, Screen 8 Voice indicator).
  ///
  /// C-001 answers 404 when the friend follows the shadow voice, which is the
  /// ordinary case; the screen then names the shadow voice alone.
  Future<VoiceSettings?> getFriendshipVoice(String friendshipId) async {
    try {
      final decoded = await _client.getJson(
        '/v1/friendships/${Uri.encodeComponent(friendshipId)}/voice',
      );
      try {
        return VoiceSettings.fromJson(decoded);
      } on FormatException catch (error) {
        throw ApiException(MalformedResponseFailure(detail: error.message));
      }
    } on ApiException catch (error) {
      if (error.failure is NotFoundFailure) {
        return null;
      }
      rethrow;
    }
  }

  /// Withdraws shadow consent for a friendship (`PATCH /v1/friendships/{id}`
  /// with `shadowConsent: none`; FEAT-010).
  Future<ThreadFriendship> withdrawConsent(String friendshipId) async {
    final decoded = await _client.patchJson(
      '/v1/friendships/${Uri.encodeComponent(friendshipId)}',
      body: {'shadowConsent': 'none'},
    );
    return ThreadFriendship.fromJson(decoded);
  }

  /// Files a report against the thread, or against one message when named
  /// (`POST /v1/reports`; FEAT-010, Screen 8).
  Future<ThreadReportEntity> createReport({
    required String threadId,
    required String category,
    required String detail,
    String? messageId,
  }) async {
    final decoded = await _client.postJson(
      '/v1/reports',
      body: {
        'threadId': threadId,
        'category': category,
        'detail': detail,
        'messageId': ?messageId,
      },
    );
    return ThreadReportEntity.fromJson(decoded);
  }

  /// Lists the viewer's own blocks so the thread knows whether it is blocked
  /// by them or unavailable because the other person blocked them
  /// (`GET /v1/blocks`; FEAT-010).
  Future<ThreadBlockPage> listBlocks({int limit = 100}) async {
    final decoded = await _client.getJson(
      '/v1/blocks',
      query: {'limit': '$limit'},
    );
    return ThreadBlockPage.fromJson(decoded);
  }

  /// Blocks the other person (`POST /v1/blocks`; Screen 8, FEAT-010).
  Future<ThreadBlockEntity> createBlock(String blockedUserId) async {
    final decoded = await _client.postJson(
      '/v1/blocks',
      body: {'blockedUserId': blockedUserId},
    );
    return ThreadBlockEntity.fromJson(decoded);
  }

  /// Removes the viewer's block (`DELETE /v1/blocks/{blockId}`; FEAT-010).
  /// Consent stays none until it is granted again.
  Future<void> deleteBlock(String blockId) =>
      _client.delete('/v1/blocks/${Uri.encodeComponent(blockId)}');

  /// Lists the viewer's filed reports newest first (`GET /v1/reports`;
  /// Screen 8 Report status notice, FEAT-010).
  Future<ThreadReportPage> listReports({int limit = 100}) async {
    final decoded = await _client.getJson(
      '/v1/reports',
      query: {'limit': '$limit'},
    );
    return ThreadReportPage.fromJson(decoded);
  }

  String _threadPath(String threadId) =>
      '/v1/threads/${Uri.encodeComponent(threadId)}';

  String _proposalPath(String proposalId) =>
      '/v1/thread-proposals/${Uri.encodeComponent(proposalId)}';
}
