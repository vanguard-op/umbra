import '../../../core/api/api_client.dart';
import 'connections_models.dart';

/// The Screen 14 slice of C-001: the owner's grants, the consent URL, and
/// revocation (FEAT-006).
///
/// Every call goes through [ApiClient], so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place.
class ConnectionsApi {
  const ConnectionsApi(this._client);

  final ApiClient _client;

  /// Lists the owner's Google and Microsoft grants (`GET /v1/connections`).
  Future<ConnectionPage> listConnections({
    String? cursor,
    int limit = 100,
  }) async {
    final decoded = await _client.getJson(
      '/v1/connections',
      query: {'limit': '$limit', 'cursor': ?cursor},
    );
    return ConnectionPage.fromJson(decoded);
  }

  /// Asks for a provider consent URL (`POST /v1/connections/authorizations`).
  ///
  /// The provider callback and the vault write happen outside this JSON
  /// surface; the client only opens the returned URL in the system browser.
  Future<ConnectionAuthorization> createAuthorization(String provider) async {
    final decoded = await _client.postJson(
      '/v1/connections/authorizations',
      body: {'provider': provider},
    );
    return ConnectionAuthorization.fromJson(decoded);
  }

  /// Revokes a grant and deletes its vault reference
  /// (`DELETE /v1/connections/{connectionId}`). The contract answers 204 with
  /// no body.
  Future<void> revokeConnection(String connectionId) {
    return _client.delete(
      '/v1/connections/${Uri.encodeComponent(connectionId)}',
    );
  }
}
