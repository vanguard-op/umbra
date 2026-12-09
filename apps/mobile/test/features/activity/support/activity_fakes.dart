import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/activity/data/activity_api.dart';
import 'package:umbra/features/activity/data/activity_cache.dart';
import 'package:umbra/features/activity/data/activity_models.dart';
import 'package:umbra/features/activity/data/activity_providers.dart';
import 'package:umbra/features/home/data/home_models.dart';

/// The category payload a fixture uses when the test does not name one.
ActionParameters activityParameters(
  String category, {
  String description = 'Move the planning call to ten',
  int costCents = 0,
  String merchant = 'Acme Supply',
  String currency = 'USD',
}) {
  return switch (category) {
    'messaging' => const MessagingParameters(
      recipient: 'ravi@example.com',
      subject: 'Thursday planning call',
      body: 'We moved the call to ten. See you then.',
    ),
    'purchase' => PurchaseParameters(
      merchant: merchant,
      amountCents: costCents > 0 ? costCents : 1200,
      currency: currency,
    ),
    'data_share' => const DataShareParameters(
      recipient: 'Ravi Patel',
      dataDescription: 'Preferred meeting times',
      purpose: 'Find a time that works for both of you',
    ),
    _ => SchedulingParameters(
      title: description,
      startsAt: DateTime.utc(2026, 12, 6, 10),
      endsAt: DateTime.utc(2026, 12, 6, 11),
      participants: const ['ravi@example.com'],
      location: 'Studio',
    ),
  };
}

/// One immutable plan snapshot for the version-history tests.
ActionVersion activityVersion(
  String source, {
  int versionNumber = 1,
  String category = 'scheduling',
  String description = 'Move the planning call to ten',
  ActionParameters? parameters,
  int costCents = 0,
  DateTime? createdAt,
}) {
  final resolved =
      parameters ??
      activityParameters(
        category,
        costCents: costCents,
        description: description,
      );
  return ActionVersion(
    versionNumber: versionNumber,
    source: source,
    description: description,
    parameters: resolved,
    costCents: costCents,
    createdAt: createdAt ?? DateTime.utc(2026, 12, 5, 9),
  );
}

/// One action with stable defaults for the Screen 15 and 16 tests.
ActivityAction activityAction(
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
  ActionParameters? parameters,
  List<ActionVersion>? versions,
  String merchant = 'Acme Supply',
  String currency = 'USD',
  String? failureReason,
}) {
  final created = createdAt ?? DateTime.utc(2026, 12, 5, 9);
  final action = ActionEntity(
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
  final resolvedParameters =
      parameters ??
      activityParameters(
        category,
        description: description,
        costCents: costCents,
        merchant: merchant,
        currency: currency,
      );
  final resolvedVersions =
      versions ??
      [
        activityVersion(
          'proposed',
          description: description,
          parameters: resolvedParameters,
          costCents: costCents,
          createdAt: created,
        ),
      ];
  return ActivityAction(
    action: action,
    parameters: resolvedParameters,
    versions: resolvedVersions,
    json: {
      ...action.toJson(),
      'parameters': resolvedParameters.toJson(),
      'versions': [for (final version in resolvedVersions) version.toJson()],
      'failureReason': ?failureReason,
    },
    failureReason: failureReason,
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
    List<ActivityAction>? actions,
    this.detail,
    List<ApprovalEntity>? approvals,
    this.listFailure,
    this.detailFailure,
    this.approvalsFailure,
    this.undoFailure,
    this.authenticationFailure,
    this.authenticationUrl = 'https://checkout.stripe.test/auth/session',
    this.authenticationExpiresAt,
  }) : actions = actions ?? const [],
       approvals = approvals ?? const [];

  List<ActivityAction> actions;
  ActivityAction? detail;
  List<ApprovalEntity> approvals;
  ApiFailure? listFailure;
  ApiFailure? detailFailure;
  ApiFailure? approvalsFailure;
  ApiFailure? undoFailure;
  ApiFailure? authenticationFailure;
  String authenticationUrl;
  DateTime? authenticationExpiresAt;

  int listCalls = 0;
  int detailCalls = 0;
  int approvalCalls = 0;
  int undoCalls = 0;
  int authenticationCalls = 0;
  List<String> lastStatuses = const [];
  String? lastCategory;
  String? lastCursor;
  DateTime? lastFrom;
  DateTime? lastTo;

  @override
  Future<ActivityActionPage> listActions({
    List<String> statuses = const [],
    String? category,
    DateTime? from,
    DateTime? to,
    String? cursor,
    int limit = 100,
  }) async {
    listCalls++;
    lastStatuses = statuses;
    lastCategory = category;
    lastCursor = cursor;
    lastFrom = from;
    lastTo = to;
    if (listFailure != null) {
      throw ApiException(listFailure!);
    }
    final filtered = [
      for (final action in actions)
        if ((statuses.isEmpty || statuses.contains(action.action.status)) &&
            (category == null || action.action.category == category) &&
            (from == null || !action.action.createdAt.isBefore(from)) &&
            (to == null || !action.action.createdAt.isAfter(to)))
          action,
    ];
    return ActivityActionPage(items: filtered, nextCursor: null);
  }

  @override
  Future<ActivityAction> getAction(String actionId) async {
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
  Future<ActionAuthentication> createAuthentication(String actionId) async {
    authenticationCalls++;
    if (authenticationFailure != null) {
      throw ApiException(authenticationFailure!);
    }
    return ActionAuthentication(
      authenticationUrl: authenticationUrl,
      expiresAt: authenticationExpiresAt ?? DateTime.utc(2026, 12, 5, 12, 30),
    );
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
  Future<ActivityAction> undoAction(String actionId) async {
    undoCalls++;
    if (undoFailure != null) {
      throw ApiException(undoFailure!);
    }
    final found = detail ?? _find(actionId);
    if (found == null) {
      throw const ApiException(NotFoundFailure());
    }
    final undone = found.withAction(found.action.copyWith(status: 'undone'));
    detail = undone;
    actions = [
      for (final action in actions)
        if (action.action.id == actionId) undone else action,
    ];
    return undone;
  }

  ActivityAction? _find(String actionId) {
    for (final action in actions) {
      if (action.action.id == actionId) {
        return action;
      }
    }
    return null;
  }
}

/// Opens the Stripe step without the platform plugin.
class FakeActivityBrowserLauncher implements ActivityBrowserLauncher {
  FakeActivityBrowserLauncher({this.opens = true});

  bool opens;
  final List<String> opened = [];

  @override
  Future<bool> open(String url) async {
    opened.add(url);
    return opens;
  }
}

/// An in-memory activity cache so a widget test never touches preferences.
class FakeActivityCache implements ActivityCache {
  FakeActivityCache({this.page});

  ActivityActionPage? page;
  int writes = 0;

  @override
  Future<ActivityActionPage?> readActions() async => page;

  @override
  Future<void> writeActions(ActivityActionPage page) async {
    this.page = page;
    writes++;
  }
}
