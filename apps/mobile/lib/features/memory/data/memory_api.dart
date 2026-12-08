import '../../../core/api/api_client.dart';
import 'memory_models.dart';

/// The Screen 17 slice of C-001: read, add, correct, confirm, and delete what
/// the shadow remembers (FEAT-002).
///
/// Every call goes through [ApiClient], so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place.
class MemoryApi {
  const MemoryApi(this._client);

  final ApiClient _client;

  /// Lists the owner's memories newest first (`GET /v1/shadow-memories`,
  /// Screen 17).
  ///
  /// [status] narrows the page to one lifecycle state; the owner-shadow thread
  /// reads the proposed page and Home reads it for the card's Proposal state.
  Future<ShadowMemoryPage> list({String? status, int limit = 100}) async {
    final decoded = await _client.getJson(
      '/v1/shadow-memories',
      query: {'limit': '$limit', 'status': ?status},
    );
    return ShadowMemoryPage.fromJson(decoded);
  }

  /// Adds a memory directly (`POST /v1/shadow-memories`, Screen 17).
  Future<ShadowMemory> create({
    required String kind,
    required String content,
  }) async {
    final decoded = await _client.postJson(
      '/v1/shadow-memories',
      body: {'kind': kind, 'content': content},
    );
    return ShadowMemory.fromJson(decoded);
  }

  /// Corrects a statement or confirms a proposed memory
  /// (`PATCH /v1/shadow-memories/{memoryId}`, FEAT-002).
  Future<ShadowMemory> update(
    String memoryId, {
    String? content,
    String? status,
  }) async {
    final decoded = await _client.patchJson(
      '/v1/shadow-memories/${Uri.encodeComponent(memoryId)}',
      body: {'content': ?content, 'status': ?status},
    );
    return ShadowMemory.fromJson(decoded);
  }

  /// Deletes a memory so the shadow stops citing it immediately
  /// (`DELETE /v1/shadow-memories/{memoryId}`, FEAT-002, NFR-032).
  Future<void> delete(String memoryId) async {
    await _client.delete(
      '/v1/shadow-memories/${Uri.encodeComponent(memoryId)}',
    );
  }
}
