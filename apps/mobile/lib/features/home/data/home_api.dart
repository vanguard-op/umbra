import '../../../core/api/api_client.dart';
import 'home_models.dart';

/// The Home and Conversations slice of C-001: the owner's thread rows and the
/// approvals waiting on a decision (Screens 6 and 7, FEAT-004, FEAT-007).
///
/// Every call goes through [ApiClient] so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place. The digest card is
/// FEAT-012 and arrives with its phase.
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
}
