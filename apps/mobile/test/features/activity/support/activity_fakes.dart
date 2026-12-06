import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/activity/data/activity_api.dart';
import 'package:umbra/features/activity/data/activity_cache.dart';
import 'package:umbra/features/home/data/home_models.dart';

/// One action with stable defaults for the Screen 15 and 16 tests.
ActionEntity activityAction(
  String id, {
  String status = 'executed',
  String category = 'scheduling',
  String targetService = 'calendar',
  String description = 'Move the planning call to ten',
  String riskLevel = 'low',
  bool reversible = true,
  int costCents = 0,
  String? externalReference,
  DateTime? createdAt,
  DateTime? executedAt,
}) {
  final created = createdAt ?? DateTime.utc(2026, 12, 5, 9);
  return ActionEntity(
    id: id,
    threadId: 'thread-1',
    actorShadowId: 'shadow-1',
    ownerUserId: 'user-1',
    category: category,
    targetService: targetService,
    description: description,
    riskLevel: riskLevel,
    status: status,
    reversible: reversible,
    costCents: costCents,
    externalReference: externalReference,
    createdAt: created,
    executedAt: executedAt ?? (status == 'executed' ? created : null),
  );
}

ApprovalEntity activityApproval(
  String id, {
  String actionId = 'action-1',
  String status = 'approved',
  String? note,
  DateTime? decidedAt,
}) {
  final created = DateTime.utc(2026, 12, 5, 8);
  return ApprovalEntity(
    id: id,
    actionId: actionId,
    ownerUserId: 'user-1',
    status: status,
    note: note,
    createdAt: created,
    expiresAt: DateTime.utc(2026, 12, 5, 18),
    decidedAt: decidedAt ?? (status == 'pending' ? null : created),
  );
}

/// A scripted C-001 activity API with no network.
class FakeActivityApi implements ActivityApi {
  FakeActivityApi({
    List<ActionEntity>? actions,
    this.detail,
    List<ApprovalEntity>? approvals,
    this.listFailure,
    this.detailFailure,
    this.approvalsFailure,
    this.undoFailure,
  }) : actions = actions ?? const [],
       approvals = approvals ?? const [];

  List<ActionEntity> actions;
  ActionEntity? detail;
  List<ApprovalEntity> approvals;
  ApiFailure? listFailure;
  ApiFailure? detailFailure;
  ApiFailure? approvalsFailure;
  ApiFailure? undoFailure;

  int listCalls = 0;
  int detailCalls = 0;
  int approvalCalls = 0;
  int undoCalls = 0;
  List<String> lastStatuses = const [];
  String? lastCategory;
  String? lastCursor;

  @override
  Future<ActionPage> listActions({
    List<String> statuses = const [],
    String? category,
    String? cursor,
    int limit = 100,
  }) async {
    listCalls++;
    lastStatuses = statuses;
    lastCategory = category;
    lastCursor = cursor;
    if (listFailure != null) {
      throw ApiException(listFailure!);
    }
    final filtered = [
      for (final action in actions)
        if ((statuses.isEmpty || statuses.contains(action.status)) &&
            (category == null || action.category == category))
          action,
    ];
    return ActionPage(items: filtered, nextCursor: null);
  }

  @override
  Future<ActionEntity> getAction(String actionId) async {
    detailCalls++;
    if (detailFailure != null) {
      throw ApiException(detailFailure!);
    }
    final found = detail ?? _find(actionId);
    if (found == null) {
      throw const ApiException(NotFoundFailure());
    }
    return found;
  }

  @override
  Future<List<ApprovalEntity>> listApprovalsForAction(String actionId) async {
    approvalCalls++;
    if (approvalsFailure != null) {
      throw ApiException(approvalsFailure!);
    }
    return approvals;
  }

  @override
  Future<ActionEntity> undoAction(String actionId) async {
    undoCalls++;
    if (undoFailure != null) {
      throw ApiException(undoFailure!);
    }
    final found = detail ?? _find(actionId);
    if (found == null) {
      throw const ApiException(NotFoundFailure());
    }
    final undone = found.copyWith(status: 'undone');
    detail = undone;
    actions = [
      for (final action in actions)
        if (action.id == actionId) undone else action,
    ];
    return undone;
  }

  ActionEntity? _find(String actionId) {
    for (final action in actions) {
      if (action.id == actionId) {
        return action;
      }
    }
    return null;
  }
}

/// An in-memory activity cache so a widget test never touches preferences.
class FakeActivityCache implements ActivityCache {
  FakeActivityCache({this.page});

  ActionPage? page;
  int writes = 0;

  @override
  Future<ActionPage?> readActions() async => page;

  @override
  Future<void> writeActions(ActionPage page) async {
    this.page = page;
    writes++;
  }
}
