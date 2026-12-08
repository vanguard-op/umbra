import '../../../core/api/api_client.dart';
import '../../../core/api/api_failure.dart';
import '../../memory/data/memory_models.dart';
import 'home_models.dart';

/// The Home and Conversations slice of C-001: the owner's thread rows, the
/// approvals waiting on a decision, and the digest hour (Screens 6 and 7,
/// FEAT-004, FEAT-007, FEAT-012).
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

  /// Lists actions created inside a window (`GET /v1/actions`, Screen 6).
  ///
  /// Home asks for the last two days so an action proposed late yesterday and
  /// executed today is not missed; the digest then keeps only today's
  /// completions in the owner's calendar.
  Future<ActionPage> listActions({
    DateTime? from,
    DateTime? to,
    int limit = 100,
  }) async {
    final decoded = await _client.getJson(
      '/v1/actions',
      query: {
        'limit': '$limit',
        'from': ?from?.toUtc().toIso8601String(),
        'to': ?to?.toUtc().toIso8601String(),
      },
    );
    return ActionPage.fromJson(decoded);
  }

  /// Reads the owner's own shadow so the Your shadow card can name it
  /// (`GET /v1/shadows/me`, Screen 6).
  Future<HomeShadow> getShadow() async {
    final decoded = await _client.getJson('/v1/shadows/me');
    return HomeShadow.fromJson(decoded);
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

  /// Reads the digest hour Home paints (`GET /v1/notification-preference`,
  /// Screen 6 Digest card).
  ///
  /// A 404 is the contract's "no preference saved" answer, so it returns null
  /// and Home renders the digest-off state; every other failure stays typed.
  Future<int?> getDigestHour() async {
    try {
      final decoded = await _client.getJson('/v1/notification-preference');
      final raw = decoded['digestHour'];
      if (raw is! num) {
        throw const ApiException(
          MalformedResponseFailure(detail: 'digestHour is not a number.'),
        );
      }
      final hour = raw.toInt();
      if (hour < 0 || hour > 23) {
        throw const ApiException(
          MalformedResponseFailure(detail: 'digestHour is outside 0-23.'),
        );
      }
      return hour;
    } on ApiException catch (error) {
      if (error.failure is NotFoundFailure) {
        return null;
      }
      rethrow;
    }
  }
}
