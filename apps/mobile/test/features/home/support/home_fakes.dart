import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';
import 'package:umbra/core/telemetry/telemetry_event.dart';
import 'package:umbra/features/home/data/digest_models.dart';
import 'package:umbra/features/home/data/home_api.dart';
import 'package:umbra/features/home/data/home_cache.dart';
import 'package:umbra/features/home/data/home_models.dart';
import 'package:umbra/features/memory/data/memory_models.dart';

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
    this.memories = const [],
    this.proposals = const [],
    this.shadow,
    this.proposalsError = false,
    this.threadsError = false,
    this.approvalsError = false,
    this.actionsError = false,
    this.memoriesError = false,
    this.shadowError = false,
    this.createThreadError,
    this.digestHour = 9,
    this.quietStart,
    this.quietEnd,
    this.digests = const [],
    this.threadDetails = const {},
    this.actionDetails = const {},
    this.digestNotFound = false,
    this.digestError = false,
  });

  List<ThreadListItem> threads;
  List<ApprovalListItem> approvals;

  /// Kept for the iOS sweep's Home fixture; Home no longer reads actions since
  /// the digest contract exposes its own counts.
  List<ActionEntity> actions;
  List<ShadowMemory> memories;
  List<HomeThreadProposal> proposals;
  HomeShadow? shadow;
  bool proposalsError;
  bool threadsError;
  bool approvalsError;
  bool actionsError;
  bool memoriesError;
  bool shadowError;
  ApiFailure? createThreadError;
  int? digestHour;
  String? quietStart;
  String? quietEnd;
  List<DigestView> digests;
  Map<String, DigestThreadDetail> threadDetails;
  Map<String, DigestActionDetail> actionDetails;
  bool digestNotFound;
  bool digestError;
  int threadCalls = 0;
  int approvalCalls = 0;
  int actionCalls = 0;
  int digestCalls = 0;
  int digestRetryCalls = 0;
  int memoryCalls = 0;
  int shadowCalls = 0;
  int proposalCalls = 0;
  int createThreadCalls = 0;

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
  Future<DigestPage> listDigests({String? cursor, int limit = 10}) async {
    digestCalls++;
    if (digestError) {
      throw const ApiException(NetworkFailure());
    }
    return DigestPage(items: digests, nextCursor: null);
  }

  @override
  Future<DigestView> getDigest(String digestId) async {
    digestCalls++;
    if (digestError) {
      throw const ApiException(NetworkFailure());
    }
    for (final digest in digests) {
      if (digest.id == digestId) {
        return digest;
      }
    }
    throw const ApiException(NotFoundFailure());
  }

  @override
  Future<void> retryDigest() async {
    digestRetryCalls++;
    if (digestError) {
      throw const ApiException(NetworkFailure());
    }
  }

  @override
  Future<DigestThreadDetail> getDigestThread(String threadId) async {
    final detail = threadDetails[threadId];
    if (detail == null) {
      throw const ApiException(NotFoundFailure());
    }
    return detail;
  }

  @override
  Future<DigestActionDetail> getDigestAction(String actionId) async {
    final detail = actionDetails[actionId];
    if (detail == null) {
      throw const ApiException(NotFoundFailure());
    }
    return detail;
  }

  @override
  Future<DigestPreference?> getDigestPreference() async {
    digestCalls++;
    if (digestError) {
      throw const ApiException(NetworkFailure());
    }
    if (digestNotFound) {
      return null;
    }
    return DigestPreference(
      digestHour: digestHour,
      quietStart: quietStart,
      quietEnd: quietEnd,
    );
  }

  @override
  Future<HomeShadow> getShadow() async {
    shadowCalls++;
    if (shadowError) {
      throw const ApiException(NetworkFailure());
    }
    return shadow ?? const HomeShadow(id: 'shadow-1', name: 'Sable');
  }

  @override
  Future<ShadowMemoryPage> listProposedMemories({int limit = 100}) async {
    memoryCalls++;
    if (memoriesError) {
      throw const ApiException(NetworkFailure());
    }
    return ShadowMemoryPage(
      items: [
        for (final memory in memories)
          if (memory.status == 'proposed') memory,
      ],
      nextCursor: null,
    );
  }

  @override
  Future<List<HomeThreadProposal>> listThreadProposals(String threadId) async {
    proposalCalls++;
    if (proposalsError) {
      throw const ApiException(NetworkFailure());
    }
    return proposals;
  }

  @override
  Future<ThreadEntity> createOwnerShadowThread() async {
    createThreadCalls++;
    if (createThreadError != null) {
      throw ApiException(createThreadError!);
    }
    final created = threadEntity(
      'thread-owner',
      kind: 'owner_shadow',
      lastMessageAt: DateTime.utc(2026, 12, 5, 11),
    );
    if (!threads.any((item) => item.thread.id == created.id)) {
      threads = [
        ThreadListItem(
          thread: created,
          waitingForOwner: false,
          pendingDecision: null,
        ),
        ...threads,
      ];
    }
    return created;
  }
}

/// An in-memory [HomeCache] so a widget test never touches the preferences
/// plugin.
class FakeHomeCache implements HomeCache {
  FakeHomeCache({
    this.threads,
    this.approvals,
    this.latestDigest,
    this.digestScreen,
    this.shadow,
    this.memories,
    this.proposals,
  });

  ThreadPage? threads;
  ApprovalPage? approvals;
  LatestDigestSnapshot? latestDigest;
  DigestScreenSnapshot? digestScreen;
  HomeShadow? shadow;
  ShadowMemoryPage? memories;
  List<HomeThreadProposal>? proposals;
  int threadWrites = 0;
  int approvalWrites = 0;
  int latestDigestWrites = 0;
  int digestScreenWrites = 0;
  int shadowWrites = 0;
  int memoryWrites = 0;
  int proposalWrites = 0;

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
  Future<LatestDigestSnapshot?> readLatestDigest() async => latestDigest;

  @override
  Future<void> writeLatestDigest(LatestDigestSnapshot snapshot) async {
    latestDigest = snapshot;
    latestDigestWrites++;
  }

  @override
  Future<DigestScreenSnapshot?> readDigestScreen() async => digestScreen;

  @override
  Future<void> writeDigestScreen(DigestScreenSnapshot snapshot) async {
    digestScreen = snapshot;
    digestScreenWrites++;
  }

  @override
  Future<HomeShadow?> readShadow() async => shadow;

  @override
  Future<void> writeShadow(HomeShadow value) async {
    shadow = value;
    shadowWrites++;
  }

  @override
  Future<ShadowMemoryPage?> readMemories() async => memories;

  @override
  Future<void> writeMemories(ShadowMemoryPage page) async {
    memories = page;
    memoryWrites++;
  }

  @override
  Future<List<HomeThreadProposal>?> readThreadProposals() async => proposals;

  @override
  Future<void> writeThreadProposals(List<HomeThreadProposal> value) async {
    proposals = value;
    proposalWrites++;
  }
}

const _fallbackTime = Duration(days: 2);

ThreadEntity threadEntity(
  String id, {
  String kind = 'shadow_shadow',
  String status = 'active',
  List<String> pauseCauses = const [],
  String? pausedByUserId,
  DateTime? pausedAt,
  DateTime? lastMessageAt,
}) {
  final at = lastMessageAt ?? DateTime.utc(2026, 12, 5, 10);
  return ThreadEntity(
    id: id,
    kind: kind,
    status: status,
    pauseCauses: pauseCauses,
    pausedByUserId: pausedByUserId,
    pausedAt: pausedAt,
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
  List<String> pauseCauses = const [],
  String? pausedByUserId,
  DateTime? pausedAt,
  bool waitingForOwner = false,
  PendingDecision? decision,
  bool withCounterpart = true,
}) {
  final at = lastMessageAt ?? DateTime.utc(2026, 12, 5, 10);
  return ThreadListItem(
    thread: threadEntity(
      id,
      kind: kind,
      status: status,
      pauseCauses: pauseCauses,
      pausedByUserId: pausedByUserId,
      pausedAt: pausedAt,
      lastMessageAt: at,
    ),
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

/// One thread proposal card for the Aster hub tests (C-001 revision 21).
HomeThreadProposal homeThreadProposal({
  String id = 'proposal-1',
  String status = 'proposed',
  String recipientName = 'Jonas Reed',
  String recipientUserId = 'user-2',
  String draftBody = 'Jonas, are you free for dinner this week?',
  String shadowConsent = 'persistent',
  bool policyBlocked = false,
  String? policyReason,
  String? threadId,
  DateTime? createdAt,
}) {
  return HomeThreadProposal(
    id: id,
    status: status,
    recipientUserId: recipientUserId,
    recipientName: recipientName,
    draftBody: draftBody,
    shadowConsent: shadowConsent,
    policyBlocked: policyBlocked,
    policyReason: policyReason,
    threadId: threadId,
    createdAt: createdAt ?? DateTime.utc(2026, 12, 5, 10),
  );
}

/// One proposed memory for the Your shadow card tests.
ShadowMemory homeProposal({
  String id = 'memory-1',
  String kind = 'preference',
  String content = 'Prefers morning calls.',
  String? sourceThreadId,
  String? sourceMessageId,
  String status = 'proposed',
  DateTime? updatedAt,
}) {
  final at = updatedAt ?? DateTime.utc(2026, 12, 5, 10);
  return ShadowMemory(
    id: id,
    shadowId: 'shadow-1',
    kind: kind,
    content: content,
    sourceThreadId: sourceThreadId,
    sourceMessageId: sourceMessageId,
    confidence: 0.9,
    status: status,
    createdAt: at,
    updatedAt: at,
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

/// One digest for the Home card and Screen 27 tests.
DigestView digestView(
  String id, {
  String state = 'delivered',
  DateTime? periodStart,
  DateTime? periodEnd,
  DateTime? generatedAt,
  List<DigestItem> items = const [],
  DigestCounts counts = DigestCounts.empty,
  DateTime? deliveredAt,
}) {
  final end = periodEnd ?? DateTime.utc(2026, 12, 5, 9);
  return DigestView(
    id: id,
    userId: 'user-1',
    periodStart: periodStart ?? end.subtract(const Duration(days: 1)),
    periodEnd: end,
    generatedAt: generatedAt ?? end.add(const Duration(minutes: 2)),
    state: state,
    deliveredAt: deliveredAt ?? (state == 'delivered' ? end : null),
    items: items,
    counts: counts,
  );
}

/// One digest item for a thread or action target.
DigestItem digestItem(
  String id, {
  String digestId = 'digest-1',
  String category = 'resolved_thread',
  String targetType = 'thread',
  String targetId = 'thread-1',
  DateTime? occurredAt,
}) {
  return DigestItem(
    id: id,
    digestId: digestId,
    category: category,
    targetType: targetType,
    targetId: targetId,
    occurredAt: occurredAt ?? DateTime.utc(2026, 12, 5, 8),
  );
}

/// One thread detail a digest row reads live.
DigestThreadDetail digestThread(
  String id, {
  String kind = 'shadow_shadow',
  String status = 'closed',
  List<String> pauseCauses = const [],
  String name = 'Ravi Menon',
  String? shadowName = 'Sable',
  DateTime? lastMessageAt,
}) {
  return DigestThreadDetail(
    id: id,
    kind: kind,
    status: status,
    pauseCauses: pauseCauses,
    lastMessageAt: lastMessageAt ?? DateTime.utc(2026, 12, 5, 8),
    users: [
      const UserSummary(id: 'user-1', displayName: 'Dana Whitfield'),
      UserSummary(id: 'user-2', displayName: name),
    ],
    shadowNames: [?shadowName],
  );
}

/// One action detail a digest row reads live.
DigestActionDetail digestAction(
  String id, {
  String description = 'Move the planning call to ten',
  String targetService = 'calendar',
  String status = 'executed',
  String? failureReason,
  DateTime? createdAt,
  DateTime? executedAt,
}) {
  final created = createdAt ?? DateTime.utc(2026, 12, 5, 8);
  return DigestActionDetail(
    id: id,
    description: description,
    targetService: targetService,
    status: status,
    createdAt: created,
    failureReason: failureReason,
    executedAt: executedAt ?? (status == 'executed' ? created : null),
  );
}
