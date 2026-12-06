import 'package:uuid/uuid.dart';

import '../../../core/api/api_client.dart';
import '../../home/data/home_models.dart';
import 'activity_models.dart';

/// The Screen 15 and 16 slice of C-001: the owner's action log, one action,
/// its undo, and the approvals attached to it (FEAT-008, Screen 15, 16).
///
/// Every call goes through [ApiClient] so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place. The action page shape is
/// the one Home also uses, so both screens decode the same contract entity.
class ActivityApi {
  const ActivityApi(this._client);

  final ApiClient _client;

  /// Lists actions newest first (`GET /v1/actions`, Screen 15).
  ///
  /// C-001 accepts a repeated `status` parameter. [ApiClient] carries one value
  /// per key, so a tab that maps to more than one status asks for each and
  /// merges the first page; that tab reports no next cursor because a merged
  /// page has no single continuation.
  Future<ActionPage> listActions({
    List<String> statuses = const [],
    String? category,
    String? cursor,
    int limit = 100,
  }) async {
    if (statuses.length > 1) {
      final pages = <ActionPage>[];
      for (final status in statuses) {
        pages.add(
          await _listPage(
            status: status,
            category: category,
            cursor: cursor,
            limit: limit,
          ),
        );
      }
      final merged = newestFirst([
        for (final page in pages) ...page.items,
      ]);
      return ActionPage(
        items: merged.take(limit).toList(),
        nextCursor: null,
      );
    }

    return _listPage(
      status: statuses.isEmpty ? null : statuses.single,
      category: category,
      cursor: cursor,
      limit: limit,
    );
  }

  Future<ActionPage> _listPage({
    String? status,
    String? category,
    String? cursor,
    required int limit,
  }) async {
    final decoded = await _client.getJson(
      '/v1/actions',
      query: {
        'limit': '$limit',
        'status': ?status,
        'category': ?category,
        'cursor': ?cursor,
      },
    );
    return ActionPage.fromJson(decoded);
  }

  /// Reads one action (`GET /v1/actions/{actionId}`, Screen 16).
  Future<ActionEntity> getAction(String actionId) async {
    final decoded = await _client.getJson(_actionPath(actionId));
    return ActionEntity.fromJson(decoded);
  }

  /// Reverses a reversible executed action (`POST /v1/actions/{actionId}/undo`,
  /// Screen 16). The idempotency key makes a retry safe.
  Future<ActionEntity> undoAction(String actionId) async {
    final decoded = await _client.postJson(
      '${_actionPath(actionId)}/undo',
      idempotencyKey: const Uuid().v4(),
    );
    return ActionEntity.fromJson(decoded);
  }

  /// Reads every approval recorded for an action (`GET /v1/approvals` with
  /// `actionId`, Screen 16 approval history).
  Future<List<ApprovalEntity>> listApprovalsForAction(String actionId) async {
    final decoded = await _client.getJson(
      '/v1/approvals',
      query: {'actionId': actionId, 'limit': '100'},
    );
    return ApprovalPage.fromJson(decoded).items
        .map((item) => item.approval)
        .toList();
  }

  String _actionPath(String actionId) =>
      '/v1/actions/${Uri.encodeComponent(actionId)}';
}
