import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';
import 'package:umbra/core/telemetry/telemetry_event.dart';
import 'package:umbra/features/home/data/home_api.dart';
import 'package:umbra/features/home/data/home_cache.dart';
import 'package:umbra/features/home/data/home_models.dart';

/// Captures the product events a screen emits without building the telemetry
/// envelope or touching the preferences plugin.
class RecordingTelemetryClient extends TelemetryClient {
  RecordingTelemetryClient() : super(identityStore: TelemetryIdentityStore());

  final List<RecordedEvent> events = [];

  @override
  void track(
    String name, {
    Map<String, Object?> properties = const {},
    TelemetrySurface surface = TelemetrySurface.product,
  }) {
    events.add(RecordedEvent(name, properties));
  }
}

class RecordedEvent {
  const RecordedEvent(this.name, this.properties);

  final String name;
  final Map<String, Object?> properties;
}

/// A Home and Conversations API with scripted pages, no network, and call
/// counters so a test can assert that offline reads never hit the API.
class FakeHomeApi implements HomeApi {
  FakeHomeApi({
    this.threads = const [],
    this.approvals = const [],
    this.actions = const [],
    this.threadsError = false,
    this.approvalsError = false,
    this.actionsError = false,
    this.digestHour = 9,
    this.digestNotFound = false,
    this.digestError = false,
  });

  List<ThreadListItem> threads;
  List<ApprovalListItem> approvals;
  List<ActionEntity> actions;
  bool threadsError;
  bool approvalsError;
  bool actionsError;
  int? digestHour;
  bool digestNotFound;
  bool digestError;
  int threadCalls = 0;
  int approvalCalls = 0;
  int actionCalls = 0;
  int digestCalls = 0;

  @override
  Future<ThreadPage> listThreads({String? cursor, int limit = 100}) async {
    threadCalls++;
    if (threadsError) {
      throw const ApiException(NetworkFailure());
    }
    return ThreadPage(items: threads, nextCursor: null);
  }

  @override
  Future<ApprovalPage> listApprovals({
    String status = 'pending',
    int limit = 100,
  }) async {
    approvalCalls++;
    if (approvalsError) {
      throw const ApiException(NetworkFailure());
    }
    return ApprovalPage(items: approvals, nextCursor: null);
  }

  @override
  Future<int?> getDigestHour() async {
    digestCalls++;
    if (digestError) {
      throw const ApiException(NetworkFailure());
    }
    if (digestNotFound) {
      return null;
    }
    return digestHour;
  }

  @override
  Future<ActionPage> listActions({
    DateTime? from,
    DateTime? to,
    int limit = 100,
  }) async {
    actionCalls++;
    if (actionsError) {
      throw const ApiException(NetworkFailure());
    }
    return ActionPage(items: actions, nextCursor: null);
  }
}

/// An in-memory [HomeCache] so a widget test never touches the preferences
/// plugin.
class FakeHomeCache implements HomeCache {
  FakeHomeCache({this.threads, this.approvals, this.actions, this.digest});

  ThreadPage? threads;
  ApprovalPage? approvals;
  ActionPage? actions;
  HomeDigestPreference? digest;
  int threadWrites = 0;
  int approvalWrites = 0;
  int actionWrites = 0;
  int digestWrites = 0;

  @override
  Future<ThreadPage?> readThreads() async => threads;

  @override
  Future<void> writeThreads(ThreadPage page) async {
    threads = page;
    threadWrites++;
  }

  @override
  Future<ApprovalPage?> readApprovals() async => approvals;

  @override
  Future<void> writeApprovals(ApprovalPage page) async {
    approvals = page;
    approvalWrites++;
  }

  @override
  Future<ActionPage?> readActions() async => actions;

  @override
  Future<void> writeActions(ActionPage page) async {
    actions = page;
    actionWrites++;
  }

  @override
  Future<HomeDigestPreference?> readDigest() async => digest;

  @override
  Future<void> writeDigest(HomeDigestPreference preference) async {
    digest = preference;
    digestWrites++;
  }
}

const _fallbackTime = Duration(days: 2);

ThreadEntity threadEntity(
  String id, {
  String kind = 'shadow_shadow',
  String status = 'active',
  DateTime? lastMessageAt,
}) {
  final at = lastMessageAt ?? DateTime.utc(2026, 12, 5, 10);
  return ThreadEntity(
    id: id,
    kind: kind,
    status: status,
    disclosureState: 'labeled',
    createdAt: at.subtract(_fallbackTime),
    lastMessageAt: at,
  );
}

ThreadMessage threadMessage(
  String threadId, {
  String? body = 'Saturday at ten works for both of us.',
  DateTime? createdAt,
}) {
  return ThreadMessage(
    id: 'message-$threadId',
    threadId: threadId,
    senderType: 'shadow',
    body: body ?? '',
    disclosureLabel: 'Sable, an agent',
    status: 'delivered',
    createdAt: createdAt ?? DateTime.utc(2026, 12, 5, 10),
  );
}

/// The pending decision a waiting row names (C-001 PendingDecision).
PendingDecision pendingDecision({
  String approvalId = 'approval-1',
  String description = 'Move the planning call to ten',
  String category = 'scheduling',
  int costCents = 0,
  String? currency,
  DateTime? expiresAt,
}) {
  return PendingDecision(
    approvalId: approvalId,
    actionDescription: description,
    actionCategory: category,
    costCents: costCents,
    currency: currency,
    expiresAt: expiresAt ?? DateTime.utc(2026, 12, 5, 18),
  );
}

ThreadListItem threadItem(
  String id, {
  String name = 'Ravi Menon',
  String? body = 'Saturday at ten works for both of us.',
  DateTime? lastMessageAt,
  String status = 'active',
  String kind = 'shadow_shadow',
  bool waitingForOwner = false,
  PendingDecision? decision,
  bool withCounterpart = true,
}) {
  final at = lastMessageAt ?? DateTime.utc(2026, 12, 5, 10);
  return ThreadListItem(
    thread: threadEntity(id, kind: kind, status: status, lastMessageAt: at),
    counterpart: withCounterpart
        ? UserSummary(id: 'user-$id', displayName: name)
        : null,
    lastMessage: body == null
        ? null
        : ThreadLastMessage(
            message: threadMessage(id, body: body, createdAt: at),
          ),
    waitingForOwner: waitingForOwner,
    pendingDecision: decision,
  );
}

ApprovalListItem approvalItem(
  String id, {
  String threadId = 'thread-1',
  String description = 'Confirm the deposit',
  DateTime? expiresAt,
  String status = 'pending',
  int costCents = 2500,
}) {
  final created = DateTime.utc(2026, 12, 5, 9);
  return ApprovalListItem(
    approval: ApprovalEntity(
      id: id,
      actionId: 'action-$id',
      ownerUserId: 'user-1',
      status: status,
      createdAt: created,
      expiresAt: expiresAt ?? DateTime.utc(2026, 12, 5, 18),
    ),
    action: ActionEntity(
      id: 'action-$id',
      threadId: threadId,
      actorShadowId: 'shadow-1',
      ownerUserId: 'user-1',
      category: 'scheduling',
      targetService: 'calendar',
      description: description,
      riskLevel: 'medium',
      status: 'proposed',
      reversible: true,
      costCents: costCents,
      createdAt: created,
    ),
  );
}

/// One action for the digest summary tests.
ActionEntity homeAction(
  String id, {
  String status = 'executed',
  String category = 'scheduling',
  String targetService = 'calendar',
  String description = 'Move the planning call to ten',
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
    riskLevel: 'low',
    status: status,
    reversible: true,
    costCents: 0,
    createdAt: created,
    executedAt: executedAt ?? (status == 'executed' ? created : null),
  );
}
