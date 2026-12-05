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
    this.threadsError = false,
    this.approvalsError = false,
  });

  List<ThreadListItem> threads;
  List<ApprovalListItem> approvals;
  bool threadsError;
  bool approvalsError;
  int threadCalls = 0;
  int approvalCalls = 0;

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
}

/// An in-memory [HomeCache] so a widget test never touches the preferences
/// plugin.
class FakeHomeCache implements HomeCache {
  FakeHomeCache({this.threads, this.approvals});

  ThreadPage? threads;
  ApprovalPage? approvals;
  int threadWrites = 0;
  int approvalWrites = 0;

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

ThreadListItem threadItem(
  String id, {
  String name = 'Ravi Menon',
  String? body = 'Saturday at ten works for both of us.',
  DateTime? lastMessageAt,
  String status = 'active',
  String kind = 'shadow_shadow',
  bool waitingForOwner = false,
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
        : threadMessage(id, body: body, createdAt: at),
    waitingForOwner: waitingForOwner,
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
