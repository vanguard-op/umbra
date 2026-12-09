import 'package:uuid/uuid.dart';

import '../../../core/api/api_client.dart';
import '../../../core/api/api_failure.dart';
import '../../home/data/home_models.dart';
import 'activity_models.dart';

/// The Screen 15 and 16 slice of C-001: the owner's action log, one action,
/// its authentication handoff, its undo, and the approvals attached to it
/// (FEAT-006, FEAT-008, Screens 15, 16).
///
/// Every call goes through [ApiClient] so the bearer, correlation identifier,
/// refresh, and typed-failure rules stay in one place. The action shape is the
/// C-001 revision 11 entity, including the category parameters, durable
/// versions, and the Stripe authentication handoff.
class ActivityApi {
  const ActivityApi(this._client);

  final ApiClient _client;

  /// Lists actions newest first (`GET /v1/actions`, Screen 15).
  ///
  /// C-001 accepts a repeated `status` parameter. [ApiClient] carries one value
  /// per key, so a tab that maps to more than one status asks for each and
  /// merges the first page; that tab reports no next cursor because a merged
  /// page has no single continuation.
  ///
  /// [from] and [to] are the Screen 15 date range's inclusive createdAt bounds;
  /// both travel on every page so a range and a status tab compose.
  Future<ActivityActionPage> listActions({
    List<String> statuses = const [],
    String? category,
    DateTime? from,
    DateTime? to,
    String? cursor,
    int limit = 100,
  }) async {
    if (statuses.length > 1) {
      final pages = <ActivityActionPage>[];
      for (final status in statuses) {
        pages.add(
          await _listPage(
            status: status,
            category: category,
            from: from,
            to: to,
            cursor: cursor,
            limit: limit,
          ),
        );
      }
      final merged = newestFirst([for (final page in pages) ...page.items]);
      return ActivityActionPage(
        items: merged.take(limit).toList(),
        nextCursor: null,
      );
    }

    return _listPage(
      status: statuses.isEmpty ? null : statuses.single,
      category: category,
      from: from,
      to: to,
      cursor: cursor,
      limit: limit,
    );
  }

  Future<ActivityActionPage> _listPage({
    String? status,
    String? category,
    DateTime? from,
    DateTime? to,
    String? cursor,
    required int limit,
  }) async {
    final decoded = await _client.getJson(
      '/v1/actions',
      query: {
        'limit': '$limit',
        'status': ?status,
        'category': ?category,
        // C-001 bounds createdAt inclusively, so the range's first and last
        // local microseconds travel as one instant pair.
        'from': ?from?.toUtc().toIso8601String(),
        'to': ?to?.toUtc().toIso8601String(),
        'cursor': ?cursor,
      },
    );
    return _decode(
      () => ActivityActionPage.fromJson(decoded),
      what: 'the action page',
    );
  }

  /// Reads one action (`GET /v1/actions/{actionId}`, Screen 16).
  Future<ActivityAction> getAction(String actionId) async {
    final decoded = await _client.getJson(_actionPath(actionId));
    return _decode(() => ActivityAction.fromJson(decoded), what: 'the action');
  }

  /// Opens or resumes the Stripe-hosted authentication step for a challenged
  /// purchase (`POST /v1/actions/{actionId}/authentication`, Screen 16).
  ///
  /// The returned URL is a capability secret and is handed straight to the
  /// browser launcher; it is never stored on the action record or logged.
  Future<ActionAuthentication> createAuthentication(String actionId) async {
    final decoded = await _client.postJson(
      '${_actionPath(actionId)}/authentication',
    );
    return _decode(
      () => ActionAuthentication.fromJson(decoded),
      what: 'the authentication handoff',
    );
  }

  /// Reverses a reversible executed action (`POST /v1/actions/{actionId}/undo`,
  /// Screen 16). For a purchase this refunds the full amount through Stripe.
  /// The idempotency key makes a retry safe.
  Future<ActivityAction> undoAction(String actionId) async {
    final decoded = await _client.postJson(
      '${_actionPath(actionId)}/undo',
      idempotencyKey: const Uuid().v4(),
    );
    return _decode(
      () => ActivityAction.fromJson(decoded),
      what: 'the undone action',
    );
  }

  /// Reads every approval recorded for an action (`GET /v1/approvals` with
  /// `actionId`, Screen 16 approval history).
  Future<List<ApprovalEntity>> listApprovalsForAction(String actionId) async {
    final decoded = await _client.getJson(
      '/v1/approvals',
      query: {'actionId': actionId, 'limit': '100'},
    );
    try {
      return ApprovalPage.fromJson(decoded).items
          .map((item) => item.approval)
          .toList();
    } on FormatException {
      throw const ApiException(
        MalformedResponseFailure(
          detail: 'The approval page did not match the contract shape.',
        ),
      );
    } on TypeError {
      throw const ApiException(
        MalformedResponseFailure(
          detail: 'The approval page did not match the contract shape.',
        ),
      );
    }
  }

  String _actionPath(String actionId) =>
      '/v1/actions/${Uri.encodeComponent(actionId)}';

  /// Turns a shape mismatch into the typed failure the screen already renders
  /// instead of letting a decode error escape as an untyped exception.
  T _decode<T>(T Function() decode, {required String what}) {
    try {
      return decode();
    } on FormatException {
      throw ApiException(
        MalformedResponseFailure(
          detail: 'The API response for $what did not match the contract.',
        ),
      );
    } on TypeError {
      throw ApiException(
        MalformedResponseFailure(
          detail: 'The API response for $what did not match the contract.',
        ),
      );
    }
  }
}
