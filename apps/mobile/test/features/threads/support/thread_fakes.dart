import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/storage/outbox_store.dart';
import 'package:umbra/features/threads/data/thread_api.dart';
import 'package:umbra/features/threads/data/thread_cache.dart';
import 'package:umbra/features/settings/data/voice_models.dart';
import 'package:umbra/features/threads/data/thread_models.dart';

final threadTestNow = DateTime.utc(2026, 12, 5, 12);
final threadTestCreatedAt = DateTime.utc(2026, 12, 5, 10);

ThreadUserSummary threadUser({
  String id = 'user-1',
  String displayName = 'Dana Whitfield',
}) => ThreadUserSummary(id: id, displayName: displayName);

ThreadShadow threadShadow({
  String id = 'shadow-1',
  String userId = 'user-1',
  String name = "Dana's shadow",
  String tone = 'warm',
  String formality = 'neutral',
  String replyLength = 'balanced',
  String emojiUse = 'sparing',
}) => ThreadShadow(
  id: id,
  userId: userId,
  name: name,
  tone: tone,
  formality: formality,
  replyLength: replyLength,
  emojiUse: emojiUse,
  status: 'active',
  modelVersion: 'test-model',
  createdAt: threadTestCreatedAt,
);

ThreadEntity threadEntity({
  String id = 'thread-1',
  String kind = 'shadow_shadow',
  String status = 'active',
  List<String> pauseCauses = const [],
  String? pausedByUserId,
  DateTime? pausedAt,
}) => ThreadEntity(
  id: id,
  kind: kind,
  status: status,
  pauseCauses: pauseCauses,
  pausedByUserId: pausedByUserId,
  pausedAt: pausedAt,
  disclosureState: 'labeled',
  createdAt: threadTestCreatedAt.subtract(const Duration(days: 1)),
  lastMessageAt: threadTestCreatedAt,
);

ThreadDetailEntity threadDetail({
  ThreadEntity? thread,
  String kind = 'shadow_shadow',
  String status = 'active',
  String friendName = 'Ravi Menon',
  String friendId = 'user-2',
  List<ThreadProposalCardEntity> proposals = const [],
}) {
  final ownerShadow = kind == 'owner_shadow';
  return ThreadDetailEntity(
    proposals: proposals,
    thread: thread ?? threadEntity(kind: kind, status: status),
    participants: [
      ThreadParticipantEntity(
        id: 'participant-1',
        threadId: 'thread-1',
        userId: 'user-1',
        role: 'owner',
        joinedAt: threadTestCreatedAt,
      ),
      if (!ownerShadow)
        ThreadParticipantEntity(
          id: 'participant-2',
          threadId: 'thread-1',
          userId: friendId,
          role: 'recipient',
          joinedAt: threadTestCreatedAt,
        ),
    ],
    users: [
      threadUser(),
      if (!ownerShadow) threadUser(id: friendId, displayName: friendName),
    ],
    shadows: [
      threadShadow(),
      if (!ownerShadow)
        threadShadow(
          id: 'shadow-2',
          userId: friendId,
          name: "$friendName's shadow",
        ),
    ],
  );
}

ThreadMessageEntity threadMessage({
  String id = 'message-1',
  String body = 'Saturday at ten works for both of us.',
  String senderType = 'shadow',
  String? senderUserId,
  String? senderShadowId = 'shadow-2',
  String disclosureLabel = "Ravi's shadow",
  String status = 'delivered',
  String? memoryOutcome,
  DateTime? createdAt,
}) => ThreadMessageEntity(
  id: id,
  threadId: 'thread-1',
  senderType: senderType,
  senderUserId: senderUserId,
  senderShadowId: senderType == 'shadow' ? senderShadowId : null,
  body: body,
  disclosureLabel: disclosureLabel,
  status: status,
  memoryOutcome: memoryOutcome,
  createdAt: createdAt ?? threadTestCreatedAt,
);

ThreadMessageHold threadHold({
  String id = 'hold-1',
  String messageId = 'message-held',
  String category = 'self_harm',
  double? severity = 0.82,
  String reason = 'The message describes self-harm intent.',
  String status = 'held',
}) => ThreadMessageHold(
  id: id,
  messageId: messageId,
  category: category,
  severity: severity,
  reason: reason,
  status: status,
  createdAt: threadTestCreatedAt,
);

ThreadMessageItem threadItem({
  ThreadMessageEntity? message,
  ThreadMessageHold? hold,
}) => ThreadMessageItem(message: message ?? threadMessage(), hold: hold);

ThreadProposalEntity threadProposal({
  String id = 'proposal-1',
  String status = 'proposed',
  String draftBody = 'Jonas, are you free for dinner this week?',
  String? threadId,
  String recipientUserId = 'user-2',
}) => ThreadProposalEntity(
  id: id,
  ownerUserId: 'user-1',
  friendshipId: 'friendship-1',
  recipientUserId: recipientUserId,
  draftBody: draftBody,
  status: status,
  threadId: threadId,
  createdAt: threadTestCreatedAt,
  decidedAt: status == 'proposed' ? null : threadTestNow,
);

ThreadProposalCardEntity threadProposalCard({
  String id = 'proposal-1',
  String status = 'proposed',
  String recipientName = 'Jonas Reed',
  String draftBody = 'Jonas, are you free for dinner this week?',
  String shadowConsent = 'persistent',
  bool policyBlocked = false,
  String? policyReason,
  ThreadEntity? thread,
}) => ThreadProposalCardEntity(
  proposal: threadProposal(
    id: id,
    status: status,
    draftBody: draftBody,
    threadId: thread?.id,
  ),
  recipient: ThreadUserSummary(id: 'user-2', displayName: recipientName),
  shadowConsent: shadowConsent,
  policyBlocked: policyBlocked,
  policyReason: policyReason,
  thread: thread,
);

ThreadApprovalListItem threadApproval({
  String id = 'approval-1',
  String threadId = 'thread-1',
  String description = 'Book a table for two on Saturday at 7:00 PM.',
  DateTime? expiresAt,
  String status = 'pending',
  int costCents = 1250,
  String riskLevel = 'medium',
  String category = 'scheduling',
}) {
  final created = threadTestCreatedAt;
  return ThreadApprovalListItem(
    approval: ThreadApproval(
      id: id,
      actionId: 'action-$id',
      ownerUserId: 'user-1',
      status: status,
      createdAt: created,
      expiresAt: expiresAt ?? threadTestNow.add(const Duration(hours: 6)),
    ),
    action: ThreadAction(
      id: 'action-$id',
      threadId: threadId,
      actorShadowId: 'shadow-1',
      ownerUserId: 'user-1',
      category: category,
      targetService: 'calendar',
      description: description,
      riskLevel: riskLevel,
      status: 'proposed',
      reversible: true,
      costCents: costCents,
      createdAt: created,
    ),
  );
}

ThreadFriendship threadFriendship({
  String id = 'friendship-1',
  String shadowConsent = 'persistent',
  String status = 'accepted',
}) => ThreadFriendship(
  id: id,
  requesterId: 'user-1',
  addresseeId: 'user-2',
  status: status,
  shadowConsent: shadowConsent,
  createdAt: threadTestCreatedAt,
);

ThreadFriendshipPage threadFriendshipPage({
  String shadowConsent = 'persistent',
  String status = 'accepted',
}) => ThreadFriendshipPage(
  items: [
    ThreadFriendshipItem(
      friendship: threadFriendship(
        shadowConsent: shadowConsent,
        status: status,
      ),
      counterpart: threadUser(id: 'user-2', displayName: 'Ravi Menon'),
    ),
  ],
  nextCursor: null,
);

ThreadReportEntity threadReport({
  String id = 'report-1',
  String category = 'impersonation',
  String status = 'open',
  String? threadId = 'thread-1',
  DateTime? createdAt,
  DateTime? resolvedAt,
}) => ThreadReportEntity(
  id: id,
  reporterUserId: 'user-1',
  reporterRef: 'ref-1',
  source: 'user',
  category: category,
  detail: 'The shadow claimed to be Ravi.',
  status: status,
  threadId: threadId,
  createdAt: createdAt ?? threadTestCreatedAt,
  resolvedAt: resolvedAt,
);

ThreadBlockEntity threadBlock({
  String id = 'block-1',
  String userId = 'user-1',
  String blockedUserId = 'user-2',
}) => ThreadBlockEntity(
  id: id,
  userId: userId,
  blockedUserId: blockedUserId,
  createdAt: threadTestCreatedAt,
);

/// A scripted C-001 thread API with no network.
class FakeThreadApi implements ThreadApi {
  FakeThreadApi({
    ThreadDetailEntity? detail,
    List<ThreadMessageItem>? messages,
    this.approval,
    ThreadFriendshipPage? friendships,
    this.friendshipsError,
    this.detailError,
    this.messagesError,
    this.sendError,
    this.pauseError,
    this.takeoverError,
    this.withdrawError,
    this.reportError,
    this.decisionError,
    List<ThreadBlockEntity>? blocks,
    List<ThreadReportEntity>? reports,
    this.blocksError,
    this.reportsError,
    this.voiceOverride,
    this.voiceError,
    this.sendProposalError,
    this.cancelProposalError,
    this.updateProposalError,
    this.autoReply = false,
  }) : detail = detail ?? threadDetail(),
       messages = messages ?? [threadItem()],
       friendships = friendships ?? threadFriendshipPage(),
       blocks = blocks ?? const [],
       reports = reports ?? const [];

  ThreadDetailEntity detail;
  List<ThreadMessageItem> messages;
  ThreadApprovalListItem? approval;
  ThreadFriendshipPage friendships;
  ApiFailure? friendshipsError;
  ApiFailure? detailError;
  ApiFailure? messagesError;
  ApiFailure? sendError;
  ApiFailure? pauseError;
  ApiFailure? takeoverError;
  ApiFailure? withdrawError;
  ApiFailure? reportError;
  ApiFailure? decisionError;
  List<ThreadBlockEntity> blocks;
  List<ThreadReportEntity> reports;
  ApiFailure? blocksError;
  ApiFailure? reportsError;
  VoiceSettings? voiceOverride;
  ApiFailure? voiceError;
  ApiFailure? sendProposalError;
  ApiFailure? cancelProposalError;
  ApiFailure? updateProposalError;
  int voiceReadCalls = 0;
  int sendProposalCalls = 0;
  int cancelProposalCalls = 0;
  int updateProposalCalls = 0;
  String? lastProposalDraft;

  /// When true, a sent message is followed by a shadow reply in the history
  /// the next read returns, as the runtime turn would leave it.
  bool autoReply;

  int getCalls = 0;
  int messageCalls = 0;
  int sendCalls = 0;
  int updateCalls = 0;
  String? lastUpdateStatus;
  int takeoverCalls = 0;
  int reportCalls = 0;
  int decisionCalls = 0;
  int withdrawCalls = 0;
  int blockCalls = 0;
  int unblockCalls = 0;
  int reportReadCalls = 0;
  String? lastBlockedUserId;
  String? lastDeletedBlockId;

  String? lastSentBody;
  String? lastSentKey;
  String? lastApprovalStatus;
  ApprovalActionEdits? lastEdits;

  @override
  Future<ThreadDetailEntity> getThread(String threadId) async {
    getCalls++;
    if (detailError != null) {
      throw ApiException(detailError!);
    }
    return detail;
  }

  @override
  Future<ThreadMessagePage> listMessages(
    String threadId, {
    String? cursor,
    int limit = 50,
  }) async {
    messageCalls++;
    if (messagesError != null) {
      throw ApiException(messagesError!);
    }
    return ThreadMessagePage(items: messages, nextCursor: null);
  }

  @override
  Future<ThreadMessageItem> sendMessage(
    String threadId, {
    required String body,
    required String idempotencyKey,
  }) async {
    sendCalls++;
    lastSentBody = body;
    lastSentKey = idempotencyKey;
    if (sendError != null) {
      throw ApiException(sendError!);
    }
    final sent = threadMessage(
      id: 'message-sent',
      body: body,
      senderType: 'human',
      senderUserId: 'user-1',
      disclosureLabel: '',
      status: 'sent',
      createdAt: threadTestNow,
    );
    if (autoReply) {
      messages = [
        ...messages,
        threadItem(message: sent),
        threadItem(
          message: threadMessage(
            id: 'message-reply',
            body: 'Noted.',
            senderType: 'shadow',
            senderShadowId: 'shadow-1',
            disclosureLabel: "Dana's shadow",
            memoryOutcome: 'nothing_extracted',
            createdAt: threadTestNow.add(const Duration(minutes: 1)),
          ),
        ),
      ];
    }
    return threadItem(message: sent);
  }

  @override
  Future<ThreadEntity> updateThread(
    String threadId, {
    String? status,
    String? disclosureState,
  }) async {
    updateCalls++;
    lastUpdateStatus = status;
    if (pauseError != null) {
      throw ApiException(pauseError!);
    }
    // The server owns the cause list: pause adds the owner cause, resume
    // clears it and leaves a safety or provider cause holding the thread.
    final current = detail.thread;
    final causes = {...current.effectivePauseCauses};
    if (status == 'paused') {
      causes.add('owner');
    } else if (status == 'active') {
      causes.remove('owner');
    }
    final ownerPaused = causes.contains('owner');
    final updated = current.copyWith(
      status: status == 'closed'
          ? 'closed'
          : causes.isEmpty
          ? 'active'
          : 'paused',
      pauseCauses: causes.toList(),
      pausedByUserId: ownerPaused ? 'user-1' : null,
      pausedAt: ownerPaused ? threadTestNow : null,
    );
    detail = detail.copyWith(thread: updated);
    return updated;
  }

  @override
  Future<ThreadDetailEntity> takeOver(String threadId) async {
    takeoverCalls++;
    if (takeoverError != null) {
      throw ApiException(takeoverError!);
    }
    return detail.copyWith(thread: detail.thread.copyWith(status: 'closed'));
  }

  @override
  Future<ThreadProposalEntity> updateThreadProposal(
    String proposalId, {
    required String draftBody,
  }) async {
    updateProposalCalls++;
    lastProposalDraft = draftBody;
    if (updateProposalError != null) {
      throw ApiException(updateProposalError!);
    }
    final cards = detail.proposals;
    final card = cards.firstWhere((item) => item.proposal.id == proposalId);
    final updated = card.proposal.copyWith(draftBody: draftBody);
    detail = detail.copyWith(
      proposals: [
        for (final item in cards)
          if (item.proposal.id == proposalId)
            item.copyWith(proposal: updated)
          else
            item,
      ],
    );
    return updated;
  }

  @override
  Future<ThreadProposalSendResult> sendThreadProposal(
    String proposalId,
  ) async {
    sendProposalCalls++;
    if (sendProposalError != null) {
      throw ApiException(sendProposalError!);
    }
    final cards = detail.proposals;
    final card = cards.firstWhere((item) => item.proposal.id == proposalId);
    final spawned = threadEntity(id: 'thread-spawned');
    final updated = card.proposal.copyWith(
      status: 'confirmed',
      threadId: spawned.id,
      decidedAt: threadTestNow,
    );
    detail = detail.copyWith(
      proposals: [
        for (final item in cards)
          if (item.proposal.id == proposalId)
            item.copyWith(proposal: updated, thread: spawned)
          else
            item,
      ],
    );
    return ThreadProposalSendResult(
      proposal: updated,
      thread: spawned,
      message: threadMessage(
        id: 'message-spawned',
        body: card.proposal.draftBody,
        senderType: 'shadow',
        senderShadowId: 'shadow-1',
        disclosureLabel: "Dana's shadow",
      ),
    );
  }

  @override
  Future<ThreadProposalEntity> cancelThreadProposal(
    String proposalId,
  ) async {
    cancelProposalCalls++;
    if (cancelProposalError != null) {
      throw ApiException(cancelProposalError!);
    }
    final cards = detail.proposals;
    final card = cards.firstWhere((item) => item.proposal.id == proposalId);
    final updated = card.proposal.copyWith(
      status: 'cancelled',
      decidedAt: threadTestNow,
    );
    detail = detail.copyWith(
      proposals: [
        for (final item in cards)
          if (item.proposal.id == proposalId)
            item.copyWith(proposal: updated)
          else
            item,
      ],
    );
    return updated;
  }

  @override
  Future<ThreadApprovalPage> listApprovals({
    String status = 'pending',
    int limit = 100,
  }) async {
    return ThreadApprovalPage(items: [?approval], nextCursor: null);
  }

  @override
  Future<ThreadApprovalDecision> decideApproval(
    String approvalId, {
    required String status,
    ApprovalActionEdits? edits,
    String? note,
    required String idempotencyKey,
  }) async {
    decisionCalls++;
    lastApprovalStatus = status;
    lastEdits = edits;
    if (decisionError != null) {
      throw ApiException(decisionError!);
    }
    final item = approval ?? threadApproval();
    final edited = edits == null
        ? item.action
        : item.action.copyWith(
            description: edits.description ?? item.action.description,
            costCents: edits.costCents ?? item.action.costCents,
            status: status,
          );
    return ThreadApprovalDecision(
      approval: item.approval.copyWith(status: status),
      action: edits == null ? item.action.copyWith(status: status) : edited,
      previousAction: edits == null ? null : item.action,
    );
  }

  @override
  Future<ThreadFriendshipPage> listFriendships({
    String? status,
    int limit = 100,
  }) async {
    if (friendshipsError != null) {
      throw ApiException(friendshipsError!);
    }
    return friendships;
  }

  @override
  Future<VoiceSettings?> getFriendshipVoice(String friendshipId) async {
    voiceReadCalls++;
    if (voiceError != null) {
      throw ApiException(voiceError!);
    }
    return voiceOverride;
  }

  @override
  Future<ThreadFriendship> withdrawConsent(String friendshipId) async {
    withdrawCalls++;
    if (withdrawError != null) {
      throw ApiException(withdrawError!);
    }
    return threadFriendship(shadowConsent: 'none');
  }

  @override
  Future<ThreadBlockPage> listBlocks({int limit = 100}) async {
    if (blocksError != null) {
      throw ApiException(blocksError!);
    }
    return ThreadBlockPage(items: blocks, nextCursor: null);
  }

  @override
  Future<ThreadBlockEntity> createBlock(String blockedUserId) async {
    blockCalls++;
    lastBlockedUserId = blockedUserId;
    if (blocksError != null) {
      throw ApiException(blocksError!);
    }
    final block = threadBlock(
      id: 'block-${blocks.length + 1}',
      blockedUserId: blockedUserId,
    );
    blocks = [...blocks, block];
    return block;
  }

  @override
  Future<void> deleteBlock(String blockId) async {
    unblockCalls++;
    lastDeletedBlockId = blockId;
    if (blocksError != null) {
      throw ApiException(blocksError!);
    }
    blocks = [
      for (final block in blocks)
        if (block.id != blockId) block,
    ];
  }

  @override
  Future<ThreadReportPage> listReports({int limit = 100}) async {
    reportReadCalls++;
    if (reportsError != null) {
      throw ApiException(reportsError!);
    }
    return ThreadReportPage(items: reports, nextCursor: null);
  }

  @override
  Future<ThreadReportEntity> createReport({
    required String threadId,
    required String category,
    required String detail,
    String? messageId,
  }) async {
    reportCalls++;
    if (reportError != null) {
      throw ApiException(reportError!);
    }
    final created = threadReport(category: category);
    reports = [created, ...reports];
    return created;
  }
}

/// An in-memory thread cache so a widget test never touches preferences.
class FakeThreadCache implements ThreadCache {
  FakeThreadCache({this.snapshot});

  ThreadSnapshot? snapshot;
  int writes = 0;

  @override
  Future<ThreadSnapshot?> read(String threadId) async => snapshot;

  @override
  Future<void> write(String threadId, ThreadSnapshot value) async {
    snapshot = value;
    writes++;
  }
}

/// The outbox store Screen 8's offline writes use in tests.
class MemoryOutboxStore implements OutboxStore {
  List<OutboxEntry> entries = [];

  @override
  Future<List<OutboxEntry>> read() async => List.of(entries);

  @override
  Future<void> write(List<OutboxEntry> entries) async {
    this.entries = List.of(entries);
  }
}
