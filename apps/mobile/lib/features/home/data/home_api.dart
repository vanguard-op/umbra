import '../../../core/api/api_client.dart';
import '../../../core/api/api_failure.dart';
import '../../memory/data/memory_models.dart';
import 'digest_models.dart';
import 'home_models.dart';

/// The Home and Conversations slice of C-001: the owner's thread rows, the
/// approvals waiting on a decision, the digest hour, and the digest Screen 27
/// reads (Screens 6, 7, and 27, FEAT-004, FEAT-007, FEAT-012).
///
/// Every call goes through [ApiClient] so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place.
class HomeApi {
  const HomeApi(this._client);

  final ApiClient _client;

  /// Lists the owner's threads newest activity first (`GET /v1/threads`,
  /// Screen 7). The page carries the counterpart and last message each row
  /// renders.
  Future<ThreadPage> listThreads({String? cursor, int limit = 100}) async {
    final decoded = await _client.getJson(
      '/v1/threads',
      query: {
        'limit': '$limit',
        if (cursor != null && cursor.isNotEmpty) 'cursor': cursor,
      },
    );
    return ThreadPage.fromJson(decoded);
  }

  /// Lists the owner's approvals with their actions (`GET /v1/approvals`,
  /// Screen 6). Pending is the only state the home card shows.
  Future<ApprovalPage> listApprovals({
    String status = 'pending',
    int limit = 100,
  }) async {
    final decoded = await _client.getJson(
      '/v1/approvals',
      query: {'status': status, 'limit': '$limit'},
    );
    return ApprovalPage.fromJson(decoded);
  }

  /// Lists the owner's digests newest first (`GET /v1/digests`, Screen 27).
  ///
  /// Each digest carries its items and category counts; Home asks for one and
  /// the digest screen asks for the page that backs its earlier-digest selector.
  Future<DigestPage> listDigests({String? cursor, int limit = 10}) async {
    final decoded = await _client.getJson(
      '/v1/digests',
      query: {
        'limit': '$limit',
        if (cursor != null && cursor.isNotEmpty) 'cursor': cursor,
      },
    );
    return DigestPage.fromJson(decoded);
  }

  /// Reads one digest with its items and counts (`GET /v1/digests/{digestId}`,
  /// Screen 27).
  Future<DigestView> getDigest(String digestId) async {
    final decoded = await _client.getJson(
      '/v1/digests/${Uri.encodeComponent(digestId)}',
    );
    return DigestView.fromJson(decoded);
  }

  /// Accepts a rebuild of the latest failed digest (`POST /v1/digests/retry`,
  /// Screen 27 Failed). The contract answers 202 with no body.
  Future<void> retryDigest() async {
    await _client.send(method: 'POST', path: '/v1/digests/retry');
  }

  /// Reads one thread with its participants so a digest row can name the other
  /// participant (`GET /v1/threads/{threadId}`, Screen 27 item row).
  Future<DigestThreadDetail> getDigestThread(String threadId) async {
    final decoded = await _client.getJson(
      '/v1/threads/${Uri.encodeComponent(threadId)}',
    );
    return DigestThreadDetail.fromJson(decoded);
  }

  /// Reads one action so a digest row can name its service and result
  /// (`GET /v1/actions/{actionId}`, Screen 27 item row).
  Future<DigestActionDetail> getDigestAction(String actionId) async {
    final decoded = await _client.getJson(
      '/v1/actions/${Uri.encodeComponent(actionId)}',
    );
    return DigestActionDetail.fromJson(decoded);
  }

  /// Reads the owner's own shadow so the Your shadow card can name it
  /// (`GET /v1/shadows/me`, Screen 6).
  Future<HomeShadow> getShadow() async {
    final decoded = await _client.getJson('/v1/shadows/me');
    return HomeShadow.fromJson(decoded);
  }

  /// Reads the owner-shadow conversation's thread proposals
  /// (`GET /v1/threads/{threadId}`, C-001 ThreadDetail.proposals revision 21).
  ///
  /// Home and Conversations need the proposal state and the friend's name;
  /// Screen 8 reads the full card. A friend thread omits the property and
  /// answers an empty list.
  Future<List<HomeThreadProposal>> listThreadProposals(String threadId) async {
    final decoded = await _client.getJson(
      '/v1/threads/${Uri.encodeComponent(threadId)}',
    );
    final raw = decoded['proposals'];
    if (raw is! List) {
      return const [];
    }
    return [
      for (final item in raw)
        if (item is Map)
          HomeThreadProposal.fromJson(asObjectMap(item))
        else
          throw const ApiException(
            MalformedResponseFailure(
              detail: 'A thread proposal card is not an object.',
            ),
          ),
    ];
  }

  /// Lists the owner's proposed memories, newest first
  /// (`GET /v1/shadow-memories?status=proposed`, Screen 6 Your shadow card
  /// Proposal state, FEAT-002).
  Future<ShadowMemoryPage> listProposedMemories({int limit = 100}) async {
    final decoded = await _client.getJson(
      '/v1/shadow-memories',
      query: {'status': 'proposed', 'limit': '$limit'},
    );
    return ShadowMemoryPage.fromJson(decoded);
  }

  /// Opens the owner's conversation with their own shadow
  /// (`POST /v1/threads` with `kind: owner_shadow`, Screen 6, C-001).
  ///
  /// A 409 means the pair already has an open thread, so the existing one is
  /// returned instead of surfacing a conflict the card cannot act on.
  Future<ThreadEntity> createOwnerShadowThread() async {
    try {
      final decoded = await _client.postJson(
        '/v1/threads',
        body: {'kind': 'owner_shadow'},
      );
      return _threadFromDetail(decoded);
    } on ApiException catch (error) {
      if (error.failure is! ConflictFailure) {
        rethrow;
      }
      final page = await listThreads();
      for (final item in page.items) {
        if (item.thread.kind == 'owner_shadow') {
          return item.thread;
        }
      }
      rethrow;
    }
  }

  ThreadEntity _threadFromDetail(Map<String, Object?> decoded) {
    final thread = decoded['thread'];
    if (thread is! Map) {
      throw const ApiException(
        MalformedResponseFailure(detail: 'The created thread is absent.'),
      );
    }
    return ThreadEntity.fromJson(asObjectMap(thread));
  }

  /// Reads the digest hour and quiet window Home and Screen 27 paint
  /// (`GET /v1/notification-preference`).
  ///
  /// A 404 is the contract's "no preference saved" answer, so it returns null
  /// and the card renders the digest-off state; every other failure stays typed.
  Future<DigestPreference?> getDigestPreference() async {
    try {
      final decoded = await _client.getJson('/v1/notification-preference');
      return DigestPreference.fromJson(decoded);
    } on ApiException catch (error) {
      if (error.failure is NotFoundFailure) {
        return null;
      }
      rethrow;
    }
  }
}
