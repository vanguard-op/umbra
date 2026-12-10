// ignore_for_file: prefer_initializing_formals

import 'dart:async';
import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import '../../../core/api/api_failure.dart';
import '../../../core/connectivity/connectivity_monitor.dart';
import '../../../core/offline/offline_providers.dart';
import '../../../core/offline/replay_controller.dart';
import '../../../core/session/session_providers.dart';
import '../../../core/storage/outbox_store.dart';
import '../../../core/telemetry/telemetry_event.dart';
import '../../../core/telemetry/telemetry_providers.dart';
import '../../home/controllers/conversations_controller.dart';
import '../../home/controllers/home_controller.dart';
import '../../memory/controllers/memory_controller.dart';
import '../../memory/data/memory_models.dart';
import '../../memory/data/memory_providers.dart';
import '../../settings/data/voice_models.dart';
import '../data/thread_models.dart';
import '../data/thread_providers.dart';
import '../data/thread_selection.dart';

/// The outcome of one screen write, mapped by the widget to an inline state.
class ThreadActionResult<T> {
  const ThreadActionResult._({this.value, this.failure, this.isQueued = false});

  factory ThreadActionResult.success(T value) =>
      ThreadActionResult<T>._(value: value);

  static ThreadActionResult<T> queuedResult<T>() =>
      ThreadActionResult<T>._(isQueued: true);

  factory ThreadActionResult.failure(ApiFailure failure) =>
      ThreadActionResult<T>._(failure: failure);

  final T? value;
  final ApiFailure? failure;
  final bool isQueued;

  bool get isSuccess => value != null && failure == null;
}

/// Screen 8 state: the thread, its newest history page, the attached approval,
/// the friendship consent, and the locally optimistic messages
/// (FEAT-004, FEAT-009, FEAT-010, FEAT-011).
///
/// Reads come from C-001; the Offline state reads the last cached snapshot and
/// merges the owner's queued writes so nothing disappears while reconnecting.
class ThreadController extends AsyncNotifier<ThreadData> {
  ThreadController(this.threadId);

  static const _uuid = Uuid();

  final String threadId;

  final Set<String> _seenShadowMessageIds = {};
  final Set<String> _seenHoldIds = {};
  final Set<String> _seenProposalIds = {};
  final Map<String, String> _reportedSpawnedThreads = {};
  bool _shadowScanDone = false;
  bool _disclosureSent = false;
  bool _crisisSent = false;
  bool _resolvedSent = false;

  String get _messagesPath =>
      '/v1/threads/${Uri.encodeComponent(threadId)}/messages';

  @override
  Future<ThreadData> build() async {
    final online = ref.watch(isOnlineProvider) != false;
    // Reload when the signed-in owner changes or a queued write leaves the
    // outbox, so a replayed message replaces its queued copy.
    ref.watch(sessionStateProvider);
    final queued =
        ref.watch(outboxControllerProvider).value ?? const <OutboxEntry>[];
    final replay = ref.watch(outboxReplayProvider);
    final data = await _load(online: online, outbox: queued);
    return data.copyWith(replayFailure: _replayFailure(data, replay));
  }

  /// The failure of a replayed write that belongs to this thread, if any.
  ApiFailure? _replayFailure(ThreadData data, ReplayState replay) {
    final last = replay.lastFailure;
    if (last == null) {
      return null;
    }
    final path = last.entry.path;
    if (path == _messagesPath) {
      return last.failure;
    }
    final approval = data.approval;
    if (approval != null &&
        path ==
            '/v1/approvals/${Uri.encodeComponent(approval.approval.id)}/decision') {
      return last.failure;
    }
    final friendship = data.friendship;
    if (friendship != null &&
        path == '/v1/friendships/${Uri.encodeComponent(friendship.id)}') {
      return last.failure;
    }
    if (path == '/v1/reports') {
      try {
        final body = jsonDecode(last.entry.body ?? '{}');
        if (body is Map && body['threadId'] == threadId) {
          return last.failure;
        }
      } on FormatException {
        return null;
      }
    }
    return null;
  }

  Future<ThreadData> _load({
    required bool online,
    required List<OutboxEntry> outbox,
  }) async {
    final cache = ref.read(threadCacheProvider);
    final queued = _queuedMessages(outbox);

    if (!online) {
      final snapshot = await cache.read(threadId);
      if (snapshot == null) {
        throw const ApiException(
          NetworkFailure(detail: 'The thread is not cached on this device.'),
        );
      }
      final counterpart = counterpartFor(snapshot.detail, _currentUserId);
      final data = ThreadData(
        detail: snapshot.detail,
        messages: [...snapshot.messages, ...queued],
        approval: snapshot.approval,
        decision: null,
        friendship: snapshot.friendship,
        voiceOverride: snapshot.voiceOverride,
        offline: true,
        consentEnded: snapshot.friendship?.shadowConsent == 'none',
        friendshipEnded: snapshot.friendship?.status == 'revoked',
        takenOver: false,
        queuedMessageIds: {for (final item in queued) item.message.id},
        report: snapshot.report,
        block: snapshot.block,
        contactUnavailable: contactUnavailableFor(
          counterpart: counterpart,
          block: snapshot.block,
          friendship: snapshot.friendship,
        ),
        proposals: snapshot.proposals,
        spawnedApprovals: snapshot.spawnedApprovals,
      );
      _emitFirstView(data);
      return data;
    }

    final api = ref.read(threadApiProvider);
    final results = await Future.wait<Object?>([
      api.getThread(threadId),
      api.listMessages(threadId),
      api
          .listApprovals()
          .then<ThreadApprovalPage?>((page) => page)
          .catchError((Object _) => null),
      _read(() => api.listFriendships()),
      _read(() => api.listBlocks()),
      _read(() => api.listReports()),
    ]);

    final detail = results[0]! as ThreadDetailEntity;
    final messages = results[1]! as ThreadMessagePage;
    // Only the owner's own conversation carries memory proposals, so the
    // memory read is skipped for every thread between two people (FEAT-002).
    final proposalRead = detail.thread.kind == 'owner_shadow'
        ? await _read(
            () => ref.read(memoryApiProvider).list(status: 'proposed'),
          )
        : const _Read<ShadowMemoryPage>();
    final proposal = proposalRead.value == null
        ? null
        : proposedMemoryForThread(proposalRead.value!.items, threadId);
    final approvalPage = results[2] as ThreadApprovalPage?;
    final friendships = results[3]! as _Read<ThreadFriendshipPage>;
    final blocksRead = results[4]! as _Read<ThreadBlockPage>;
    final blocks = blocksRead.value?.items ?? const <ThreadBlockEntity>[];
    final reports = results[5]! as _Read<ThreadReportPage>;
    // The profile renders the friendship and block reads directly, so a
    // failed read there is a declared error state rather than an empty state
    // (Screen 8 Shadow profile Error, FEAT-009).
    final contactStateFailed = friendships.failed || blocksRead.failed;

    final approval = approvalPage == null || detail.thread.kind == 'owner_shadow'
        ? null
        : approvalForThread(approvalPage.items, threadId);
    // The owner-shadow conversation surfaces pending approvals from the
    // threads its proposals opened (Screen 8 Approval card).
    final spawnedApprovals = detail.thread.kind == 'owner_shadow'
        ? spawnedApprovalsFor(
            approvalPage?.items ?? const [],
            detail.proposals,
            ref.read(threadNowProvider),
          )
        : const <ThreadApprovalListItem>[];

    ThreadFriendship? friendship;
    if (friendships.value != null) {
      friendship = friendshipForCounterpart(
        detail,
        _currentUserId,
        friendships.value!.items,
      );
    }

    // The indicator names the voice actually used for this friend. A missing
    // override is the normal Inherit case; a failed read keeps the shadow voice
    // and never claims an override the screen cannot see.
    var voiceOverride = friendship?.id == null
        ? null
        : await _readVoiceOverride(friendship!.id);

    final counterpart = counterpartFor(detail, _currentUserId);
    final block = blockForCounterpart(detail, _currentUserId, blocks);
    final contactUnavailable = contactUnavailableFor(
      counterpart: counterpart,
      block: block,
      friendship: friendship,
    );
    final report = latestReportForThread(
      reports.value?.items ?? const [],
      threadId,
    );

    final data = ThreadData(
      detail: detail,
      messages: [...messages.items, ...queued],
      approval: approval,
      decision: null,
      friendship: friendship,
      voiceOverride: voiceOverride,
      offline: false,
      consentEnded: friendship?.shadowConsent == 'none',
      friendshipEnded: friendship?.status == 'revoked',
      takenOver: false,
      queuedMessageIds: {for (final item in queued) item.message.id},
      report: report,
      reportFailed: reports.failed,
      block: block,
      contactUnavailable: contactUnavailable,
      contactStateFailed: contactStateFailed,
      proposal: proposal,
      proposals: detail.proposals,
      spawnedApprovals: spawnedApprovals,
    );
    await cache.write(
      threadId,
      ThreadSnapshot(
        detail: detail,
        messages: messages.items,
        approval: approval,
        friendship: friendship,
        voiceOverride: voiceOverride,
        block: block,
        report: report,
        proposals: detail.proposals,
        spawnedApprovals: spawnedApprovals,
      ),
    );
    _emitFirstView(data);
    return data;
  }

  String get _currentUserId =>
      ref.read(sessionStateProvider).value?.user?.id ?? '';

  /// Reads the friendship voice without failing the thread; a failed read
  /// leaves the indicator on the shadow voice (Screen 8 Voice indicator).
  Future<VoiceSettings?> _readVoiceOverride(String friendshipId) async {
    try {
      return await ref.read(threadApiProvider).getFriendshipVoice(friendshipId);
    } on ApiException {
      return null;
    }
  }

  Future<_Read<T>> _read<T>(Future<T> Function() call) async {
    try {
      return _Read(value: await call());
    } on ApiException {
      return const _Read(failed: true);
    }
  }

  /// Re-reads the friendship and block the shadow profile renders after its
  /// contact state failed (Screen 8 Shadow profile Error, FEAT-009).
  ///
  /// The conversation stays usable while the retry runs, and a second failure
  /// keeps the sheet in its error state rather than showing an empty state.
  Future<bool> retryProfileContact() async {
    final current = state.value;
    if (current == null) {
      refresh();
      return false;
    }
    if (ref.read(isOnlineProvider) == false) {
      return false;
    }
    final friendships = await _read(
      () => ref.read(threadApiProvider).listFriendships(),
    );
    final blocks = await _read(() => ref.read(threadApiProvider).listBlocks());
    final latest = state.value;
    if (!ref.mounted || latest == null) {
      return false;
    }
    if (friendships.failed || blocks.failed) {
      state = AsyncData(latest.copyWith(contactStateFailed: true));
      return false;
    }
    final friendship = friendships.value == null
        ? null
        : friendshipForCounterpart(
            latest.detail,
            _currentUserId,
            friendships.value!.items,
          );
    final block = blockForCounterpart(
      latest.detail,
      _currentUserId,
      blocks.value?.items ?? const <ThreadBlockEntity>[],
    );
    final voiceOverride = friendship == null
        ? null
        : await _readVoiceOverride(friendship.id);
    final next = latest.copyWith(
      friendship: friendship,
      voiceOverride: voiceOverride,
      block: block,
      contactStateFailed: false,
      consentEnded: friendship?.shadowConsent == 'none',
      contactUnavailable: contactUnavailableFor(
        counterpart: counterpartFor(latest.detail, _currentUserId),
        block: block,
        friendship: friendship,
      ),
    );
    state = AsyncData(next);
    await _writeSnapshot(next);
    return true;
  }

  /// Keeps the Offline copy current after a write that changes block, consent,
  /// or report state, so the next launch renders the same notices.
  Future<void> _writeSnapshot(ThreadData data) {
    return ref
        .read(threadCacheProvider)
        .write(
          threadId,
          ThreadSnapshot(
            detail: data.detail,
            messages: data.messages,
            approval: data.approval,
            friendship: data.friendship,
            voiceOverride: data.voiceOverride,
            block: data.block,
            report: data.report,
            proposals: data.proposals,
            spawnedApprovals: data.spawnedApprovals,
          ),
        );
  }

  /// Rebuilds the read after a replay, a pause, or a retry.
  void refresh() {
    ref.invalidateSelf();
  }

  /// Sends the owner's message. Offline, the write joins the outbox and the
  /// composer reports it as queued instead of claiming delivery.
  Future<ThreadActionResult<ThreadMessageItem>> sendMessage(
    String body, {
    String? idempotencyKey,
  }) async {
    final current = state.value;
    if (current == null) {
      return ThreadActionResult.failure(
        const ServerFailure(detail: 'The thread is still loading.'),
      );
    }
    final key = idempotencyKey ?? _uuid.v4();
    final temporaryId = 'pending-$key';
    final temporary = ThreadMessageEntity(
      id: temporaryId,
      threadId: threadId,
      senderType: 'human',
      senderUserId: _currentUserId,
      body: body,
      disclosureLabel: '',
      status: 'sent',
      createdAt: DateTime.now().toUtc(),
    );
    state = AsyncData(
      current.copyWith(
        messages: [
          ...current.messages,
          ThreadMessageItem(message: temporary),
        ],
        pendingMessageIds: {...current.pendingMessageIds, temporaryId},
      ),
    );

    if (ref.read(isOnlineProvider) == false) {
      await ref
          .read(outboxControllerProvider.notifier)
          .enqueue(
            method: 'POST',
            path: _messagesPath,
            body: {'body': body},
            idempotencyKey: key,
          );
      if (current.isOwnerShadow) {
        _trackIntentReceived();
      }
      final queued = state.value;
      if (queued != null) {
        state = AsyncData(
          queued.copyWith(
            messages: [
              for (final item in queued.messages)
                if (item.message.id != temporaryId) item,
            ],
            pendingMessageIds: {...queued.pendingMessageIds}
              ..remove(temporaryId),
          ),
        );
      }
      return ThreadActionResult.queuedResult();
    }

    try {
      final saved = await ref
          .read(threadApiProvider)
          .sendMessage(threadId, body: body, idempotencyKey: key);
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(
          latest.copyWith(
            messages: [
              for (final item in latest.messages)
                if (item.message.id != temporaryId) item,
              saved,
            ],
            pendingMessageIds: {...latest.pendingMessageIds}
              ..remove(temporaryId),
          ),
        );
      }
      _emitHolds([saved]);
      if (state.value?.isOwnerShadow ?? false) {
        _trackIntentReceived();
        // The message is delivered; the reply and its proposal follow as the
        // runtime finishes, so the composer never waits on that refresh.
        unawaited(_refreshAfterStatement());
      }
      return ThreadActionResult.success(saved);
    } on ApiException catch (error) {
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(
          latest.copyWith(
            messages: [
              for (final item in latest.messages)
                if (item.message.id != temporaryId) item,
            ],
            pendingMessageIds: {...latest.pendingMessageIds}
              ..remove(temporaryId),
          ),
        );
      }
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// EVT-040: a thread proposal the owner has not seen before is shown.
  void _emitProposalShown(ThreadData data) {
    final telemetry = ref.read(telemetryClientProvider);
    for (final card in data.proposedThreadProposals) {
      if (_seenProposalIds.add(card.proposal.id)) {
        telemetry.track(
          TelemetryEvents.threadProposalShown,
          properties: {'status': card.proposal.status},
        );
      }
    }
  }

  /// EVT-039: the owner submitted an intent in their own shadow conversation.
  void _trackIntentReceived() {
    ref
        .read(telemetryClientProvider)
        .track(TelemetryEvents.intentReceived);
  }

  /// EVT-044: a spawned thread reports a reply, outcome, or approval in the
  /// owner's conversation. A moved thread is reported once per observed state,
  /// keyed by its status and last-message time, so re-reading the same card
  /// emits nothing (Screen 8 Spawned thread card; Flow 12).
  void _emitSpawnedOutcome(ThreadData data) {
    final telemetry = ref.read(telemetryClientProvider);
    for (final card in data.proposals) {
      final thread = card.thread;
      if (!card.spawned || thread == null) {
        continue;
      }
      final decidedAt = card.proposal.decidedAt;
      final moved =
          thread.status != 'active' ||
          (decidedAt != null && thread.lastMessageAt.isAfter(decidedAt));
      if (!moved) {
        continue;
      }
      final marker =
          '${thread.status}|${thread.lastMessageAt.toUtc().toIso8601String()}';
      if (_reportedSpawnedThreads[thread.id] == marker) {
        continue;
      }
      _reportedSpawnedThreads[thread.id] = marker;
      telemetry.track(
        TelemetryEvents.threadOutcomeReturned,
        properties: {'status': thread.status},
      );
    }
  }

  /// Re-reads the reply and the memories after the owner's statement so the
  /// proposal follows the reply (Screen 8 Memory proposal, Limited;
  /// FEAT-002).
  ///
  /// The proposal and the limited notice render from Message.memoryOutcome on
  /// the reply itself (C-001 revision 15); this refresh only brings the
  /// reply's outcome and the proposal's content into state. A failed memory
  /// read is not an outcome.
  Future<void> _refreshAfterStatement() async {
    final messagesRead = await _read(
      () => ref.read(threadApiProvider).listMessages(threadId),
    );
    final memoriesRead = await _read(() => ref.read(memoryApiProvider).list());
    // A turn may have proposed a friend thread; the detail carries the
    // proposals, so the card appears without leaving the conversation.
    final detailRead = await _read(
      () => ref.read(threadApiProvider).getThread(threadId),
    );
    final latest = state.value;
    if (!ref.mounted || latest == null) {
      return;
    }

    var next = latest;
    if (messagesRead.value != null) {
      // The server page is the authority; a message it does not carry yet (a
      // write from this session, a queued copy) stays visible rather than
      // vanishing on the refresh.
      final server = messagesRead.value!.items;
      final serverIds = {for (final item in server) item.message.id};
      final localOnly = [
        for (final item in next.messages)
          if (!serverIds.contains(item.message.id)) item,
      ];
      next = next.copyWith(messages: [...server, ...localOnly]);
    }
    next = next.copyWith(remembered: null);

    if (memoriesRead.value != null) {
      next = next.copyWith(
        proposal: proposedMemoryForThread(memoriesRead.value!.items, threadId),
      );
    }
    if (detailRead.value != null) {
      next = next.copyWith(proposals: detailRead.value!.proposals);
    }
    state = AsyncData(next);
    _emitProposalShown(next);
    // A turn may have created a thread proposal. Home's Your shadow card and
    // Conversations' pinned row read it, so both refresh on return
    // (Screen 6, Screen 7, Flow 12).
    _notifyOrchestrationChanged();
  }

  /// Re-reads the two list surfaces that carry proposal state after it
  /// changes in this conversation.
  void _notifyOrchestrationChanged() {
    ref.invalidate(homeControllerProvider);
    ref.invalidate(conversationsControllerProvider);
  }

  /// Sends a thread proposal, which opens the friend thread with the draft as
  /// its first agent message (Screen 8 Send proposal; FEAT-004, Flow 12,
  /// EVT-041, EVT-043).
  ///
  /// A refused send (consent ended, a block, a policy rule, or an open
  /// thread) opens nothing and leaves the proposal proposed; the card reads
  /// the current consent from the refreshed detail.
  Future<ThreadActionResult<ThreadProposalSendResult>> sendThreadProposal(
    String proposalId,
  ) async {
    final current = state.value;
    final card = _proposalCard(current, proposalId);
    if (card == null) {
      return ThreadActionResult.failure(
        const NotFoundFailure(detail: 'This proposal is no longer here.'),
      );
    }
    if (!card.waitsForOwner) {
      return ThreadActionResult.failure(
        const ConflictFailure(detail: 'This proposal has already been decided.'),
      );
    }
    if (card.blocked) {
      return ThreadActionResult.failure(
        const ForbiddenFailure(
          detail: 'A policy rule blocks contact with this friend.',
        ),
      );
    }
    if (card.consentNone) {
      return ThreadActionResult.failure(
        const ForbiddenFailure(
          detail: 'Shadow contact with this friend is not permitted.',
        ),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return ThreadActionResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final result = await ref
          .read(threadApiProvider)
          .sendThreadProposal(proposalId);
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          proposals: [
            for (final item in latest.proposals)
              if (item.proposal.id == proposalId)
                item.copyWith(
                  proposal: result.proposal,
                  thread: result.thread,
                  policyBlocked: false,
                  policyReason: null,
                )
              else
                item,
          ],
        );
        state = AsyncData(next);
        await _writeSnapshot(next);
      }
      ref
          .read(telemetryClientProvider)
          .track(
            TelemetryEvents.threadProposalConfirmed,
            properties: {'status': result.proposal.status},
          );
      ref
          .read(telemetryClientProvider)
          .track(
            TelemetryEvents.threadSpawned,
            properties: {'kind': result.thread.kind},
          );
      _notifyOrchestrationChanged();
      return ThreadActionResult.success(result);
    } on ApiException catch (error) {
      // A send refused because consent changed between the proposal and Send
      // must leave the card reading the current state (FEAT-004, Flow 12).
      await _refreshProposals();
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Saves an edited draft and keeps the proposal waiting for Send
  /// (Screen 8 Proposal draft editor, FEAT-004).
  Future<ThreadActionResult<ThreadProposalEntity>> editThreadProposal(
    String proposalId,
    String draftBody,
  ) async {
    final card = _proposalCard(state.value, proposalId);
    final trimmed = draftBody.trim();
    if (card == null) {
      return ThreadActionResult.failure(
        const NotFoundFailure(detail: 'This proposal is no longer here.'),
      );
    }
    if (!card.waitsForOwner) {
      return ThreadActionResult.failure(
        const ConflictFailure(detail: 'This proposal has already been decided.'),
      );
    }
    if (trimmed.isEmpty) {
      return ThreadActionResult.failure(
        const ValidationFailure(detail: 'A draft message cannot be empty.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return ThreadActionResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final updated = await ref
          .read(threadApiProvider)
          .updateThreadProposal(proposalId, draftBody: trimmed);
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          proposals: [
            for (final item in latest.proposals)
              if (item.proposal.id == proposalId)
                item.copyWith(proposal: updated)
              else
                item,
          ],
        );
        state = AsyncData(next);
        await _writeSnapshot(next);
      }
      return ThreadActionResult.success(updated);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Cancels a waiting proposal without opening a thread (Screen 8 Cancel
  /// proposal; FEAT-004, Flow 12, EVT-042).
  Future<ThreadActionResult<ThreadProposalEntity>> cancelThreadProposal(
    String proposalId,
  ) async {
    final card = _proposalCard(state.value, proposalId);
    if (card == null) {
      return ThreadActionResult.failure(
        const NotFoundFailure(detail: 'This proposal is no longer here.'),
      );
    }
    if (!card.waitsForOwner) {
      return ThreadActionResult.failure(
        const ConflictFailure(detail: 'This proposal has already been decided.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return ThreadActionResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final updated = await ref
          .read(threadApiProvider)
          .cancelThreadProposal(proposalId);
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          proposals: [
            for (final item in latest.proposals)
              if (item.proposal.id == proposalId)
                item.copyWith(proposal: updated)
              else
                item,
          ],
        );
        state = AsyncData(next);
        await _writeSnapshot(next);
      }
      ref
          .read(telemetryClientProvider)
          .track(
            TelemetryEvents.threadProposalCancelled,
            properties: {'status': updated.status},
          );
      _notifyOrchestrationChanged();
      return ThreadActionResult.success(updated);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  ThreadProposalCardEntity? _proposalCard(
    ThreadData? data,
    String proposalId,
  ) {
    for (final card in data?.proposals ?? const <ThreadProposalCardEntity>[]) {
      if (card.proposal.id == proposalId) {
        return card;
      }
    }
    return null;
  }

  /// Re-reads the proposals and their spawned approvals after a refused send
  /// so the card shows the consent the server holds now.
  Future<void> _refreshProposals() async {
    final detailRead = await _read(
      () => ref.read(threadApiProvider).getThread(threadId),
    );
    final approvalsRead = await _read(
      () => ref.read(threadApiProvider).listApprovals(),
    );
    final latest = state.value;
    if (!ref.mounted || latest == null || detailRead.value == null) {
      return;
    }
    final detail = detailRead.value!;
    final next = latest.copyWith(
      detail: detail,
      proposals: detail.proposals,
      spawnedApprovals: spawnedApprovalsFor(
        approvalsRead.value?.items ?? const [],
        detail.proposals,
        ref.read(threadNowProvider),
      ),
    );
    state = AsyncData(next);
    await _writeSnapshot(next);
  }

  /// Confirms the proposed memory so it becomes active (Screen 8 Confirm
  /// memory, FEAT-002).
  Future<ThreadActionResult<ShadowMemory>> confirmProposal() async {
    final proposal = state.value?.proposal;
    if (proposal == null) {
      return ThreadActionResult.failure(
        const NotFoundFailure(detail: 'No memory is proposed in this thread.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return ThreadActionResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final updated = await ref
          .read(memoryApiProvider)
          .update(proposal.id, status: 'active');
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(latest.copyWith(proposal: null, remembered: updated));
      }
      // Screen 17 may already hold a stale list in memory; the next read
      // rebuilds it with the confirmed state.
      ref.invalidate(memoryControllerProvider);
      return ThreadActionResult.success(updated);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Saves an edited statement, keeping it proposed until the owner confirms
  /// it (Screen 8 Memory proposal editor, FEAT-002).
  Future<ThreadActionResult<ShadowMemory>> editProposal(String content) async {
    final proposal = state.value?.proposal;
    final trimmed = content.trim();
    if (proposal == null) {
      return ThreadActionResult.failure(
        const NotFoundFailure(detail: 'No memory is proposed in this thread.'),
      );
    }
    if (trimmed.isEmpty) {
      return ThreadActionResult.failure(
        const ValidationFailure(detail: 'A memory statement cannot be empty.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return ThreadActionResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final updated = await ref
          .read(memoryApiProvider)
          .update(proposal.id, content: trimmed);
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(latest.copyWith(proposal: updated));
      }
      ref.invalidate(memoryControllerProvider);
      // EVT-030 records the correction with the memory kind and never its text.
      ref
          .read(telemetryClientProvider)
          .track(
            TelemetryEvents.memoryCorrected,
            properties: {'kind': proposal.kind},
          );
      return ThreadActionResult.success(updated);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Discards the proposal and marks the memory deleted (Screen 8 Dismiss
  /// memory, FEAT-002). The conversation continues without a note.
  Future<ThreadActionResult<ShadowMemory>> dismissProposal() async {
    final proposal = state.value?.proposal;
    if (proposal == null) {
      return ThreadActionResult.failure(
        const NotFoundFailure(detail: 'No memory is proposed in this thread.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      return ThreadActionResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      await ref.read(memoryApiProvider).delete(proposal.id);
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(latest.copyWith(proposal: null));
      }
      ref.invalidate(memoryControllerProvider);
      return ThreadActionResult.success(proposal);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Adds the viewer's owner pause (FEAT-004, EVT-035).
  ///
  /// The response is the authority on every pause cause, so the thread renders
  /// exactly what the server holds. A failed write leaves the thread unchanged
  /// (Screen 8 Pause thread Error).
  Future<ThreadActionResult<ThreadEntity>> pauseThread() => _setThreadStatus(
    'paused',
    cause: 'owner',
    event: TelemetryEvents.threadPaused,
  );

  /// Clears the viewer's owner pause without touching a safety or provider
  /// cause (FEAT-004, EVT-036). The server may still return a paused thread
  /// when another cause holds it, and that is the state rendered.
  Future<ThreadActionResult<ThreadEntity>> resumeThread() => _setThreadStatus(
    'active',
    cause: 'owner',
    event: TelemetryEvents.threadResumed,
  );

  Future<ThreadActionResult<ThreadEntity>> _setThreadStatus(
    String status, {
    required String cause,
    required String event,
  }) async {
    if (state.value == null) {
      return ThreadActionResult.failure(
        const ServerFailure(detail: 'The thread is still loading.'),
      );
    }
    if (ref.read(isOnlineProvider) == false) {
      // A pause is a delivery decision, not a queued message: claiming it
      // before the server accepts it would stop the shadows on a device that
      // has not told the server.
      return ThreadActionResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final updated = await ref
          .read(threadApiProvider)
          .updateThread(threadId, status: status);
      final latest = state.value;
      ThreadData? next;
      if (latest != null) {
        next = latest.copyWith(detail: latest.detail.copyWith(thread: updated));
        state = AsyncData(next);
      }
      ref
          .read(telemetryClientProvider)
          .track(event, properties: {'cause': cause});
      if (next != null) {
        await _writeSnapshot(next);
      }
      return ThreadActionResult.success(updated);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Takes the conversation over as the owner and stops the shadow from
  /// sending (FEAT-004, EVT-012).
  Future<ThreadActionResult<ThreadDetailEntity>> takeOver() async {
    if (ref.read(isOnlineProvider) == false) {
      return ThreadActionResult.failure(
        const NetworkFailure(detail: 'The device is offline.'),
      );
    }
    try {
      final detail = await ref.read(threadApiProvider).takeOver(threadId);
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(latest.copyWith(detail: detail, takenOver: true));
      }
      ref
          .read(telemetryClientProvider)
          .track(
            TelemetryEvents.takeoverStarted,
            properties: {'kind': detail.thread.kind},
          );
      return ThreadActionResult.success(detail);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Withdraws shadow consent for the friendship behind the thread
  /// (FEAT-010, EVT-022). Offline, the change is queued and the notice says so
  /// rather than claiming contact already stopped.
  Future<ThreadActionResult<ThreadFriendship>> withdrawConsent() async {
    final friendship = state.value?.friendship;
    if (friendship == null) {
      return ThreadActionResult.failure(
        const ForbiddenFailure(detail: 'No friendship carries this thread.'),
      );
    }
    final path = '/v1/friendships/${Uri.encodeComponent(friendship.id)}';

    if (ref.read(isOnlineProvider) == false) {
      await ref
          .read(outboxControllerProvider.notifier)
          .enqueue(
            method: 'PATCH',
            path: path,
            body: {'shadowConsent': 'none'},
          );
      return ThreadActionResult.queuedResult();
    }

    try {
      final updated = await ref
          .read(threadApiProvider)
          .withdrawConsent(friendship.id);
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(
          latest.copyWith(
            friendship: updated,
            consentEnded: true,
            detail: latest.detail.copyWith(
              thread: latest.thread.copyWith(status: 'closed'),
            ),
          ),
        );
      }
      ref
          .read(telemetryClientProvider)
          .track(
            TelemetryEvents.consentWithdrawn,
            properties: {'shadowConsent': 'none'},
          );
      return ThreadActionResult.success(updated);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Files a report (FEAT-010, EVT-023). Offline, the report joins the outbox
  /// and is confirmed only after the server accepts it.
  Future<ThreadActionResult<ThreadReportEntity>> submitReport({
    required String category,
    required String detail,
    String? messageId,
  }) async {
    if (ref.read(isOnlineProvider) == false) {
      await ref
          .read(outboxControllerProvider.notifier)
          .enqueue(
            method: 'POST',
            path: '/v1/reports',
            body: {
              'threadId': threadId,
              'category': category,
              'detail': detail,
              'messageId': ?messageId,
            },
          );
      return ThreadActionResult.queuedResult();
    }
    try {
      final report = await ref
          .read(threadApiProvider)
          .createReport(
            threadId: threadId,
            category: category,
            detail: detail,
            messageId: messageId,
          );
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(latest.copyWith(report: report, reportFailed: false));
      }
      ref
          .read(telemetryClientProvider)
          .track(
            TelemetryEvents.reportSubmitted,
            properties: {'category': category},
          );
      return ThreadActionResult.success(report);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Blocks the other person and closes the thread to new contact (Screen 8
  /// Block confirmation, FEAT-010). A failed save leaves the thread open.
  Future<ThreadActionResult<ThreadBlockEntity>> blockPerson() async {
    final current = state.value;
    if (current == null) {
      return ThreadActionResult.failure(
        const ServerFailure(detail: 'The thread is still loading.'),
      );
    }
    final counterpart = counterpartFor(current.detail, _currentUserId);
    if (counterpart == null) {
      return ThreadActionResult.failure(
        const ForbiddenFailure(detail: 'No other person is in this thread.'),
      );
    }
    try {
      final block = await ref
          .read(threadApiProvider)
          .createBlock(counterpart.id);
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          block: block,
          contactUnavailable: false,
          friendship: latest.friendship?.copyWith(status: 'blocked'),
          detail: latest.detail.copyWith(
            thread: latest.thread.copyWith(status: 'closed'),
          ),
        );
        state = AsyncData(next);
        await _writeSnapshot(next);
      }
      return ThreadActionResult.success(block);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Removes the viewer's block; consent stays none and the thread stays
  /// read-only until it is granted again (Screen 8 Unblock; FEAT-010).
  Future<ThreadActionResult<ThreadBlockEntity>> unblockPerson() async {
    final current = state.value;
    final block = current?.block;
    if (current == null || block == null) {
      return ThreadActionResult.failure(
        const NotFoundFailure(detail: 'No block applies to this thread.'),
      );
    }
    try {
      await ref.read(threadApiProvider).deleteBlock(block.id);
      final latest = state.value;
      if (latest != null) {
        final next = latest.copyWith(
          block: null,
          consentEnded: true,
          friendship: latest.friendship?.copyWith(
            status: 'accepted',
            shadowConsent: 'none',
          ),
        );
        state = AsyncData(next);
        await _writeSnapshot(next);
      }
      return ThreadActionResult.success(block);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// Retries only the report status read, leaving the conversation usable
  /// (Screen 8 Report status notice Error).
  Future<void> retryReportStatus() async {
    final section = await _read(
      () => ref.read(threadApiProvider).listReports(),
    );
    final latest = state.value;
    if (!ref.mounted || latest == null) {
      return;
    }
    state = AsyncData(
      latest.copyWith(
        report: latestReportForThread(
          section.value?.items ?? const [],
          threadId,
        ),
        reportFailed: section.failed,
      ),
    );
  }

  /// Records the owner's approval decision with any edit (FEAT-007; EVT-015,
  /// EVT-016). Offline, the decision joins the outbox.
  Future<ThreadActionResult<ThreadApprovalDecision>> decideApproval({
    required String approvalId,
    required String status,
    ApprovalActionEdits? edits,
    String? note,
  }) async {
    final path = '/v1/approvals/${Uri.encodeComponent(approvalId)}/decision';
    final body = {
      'status': status,
      if (edits != null) 'edits': edits.toJson(),
      if (note != null && note.isNotEmpty) 'note': note,
    };

    if (ref.read(isOnlineProvider) == false) {
      await ref
          .read(outboxControllerProvider.notifier)
          .enqueue(
            method: 'POST',
            path: path,
            body: body,
            idempotencyKey: _uuid.v4(),
          );
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(latest.copyWith(approvalQueued: true));
      }
      return ThreadActionResult.queuedResult();
    }

    try {
      final decision = await ref
          .read(threadApiProvider)
          .decideApproval(
            approvalId,
            status: status,
            edits: edits,
            note: note,
            idempotencyKey: _uuid.v4(),
          );
      final latest = state.value;
      if (latest != null) {
        state = AsyncData(
          latest.copyWith(
            approval: ThreadApprovalListItem(
              approval: decision.approval,
              action: decision.action,
            ),
            decision: decision,
            approvalQueued: false,
          ),
        );
      }
      final action = latest?.approval?.action;
      if (action != null) {
        ref
            .read(telemetryClientProvider)
            .track(
              status == 'approved'
                  ? TelemetryEvents.actionApproved
                  : TelemetryEvents.actionDenied,
              properties: {
                'category': action.category,
                'riskLevel': action.riskLevel,
              },
            );
      }
      return ThreadActionResult.success(decision);
    } on ApiException catch (error) {
      return ThreadActionResult.failure(error.failure);
    }
  }

  /// The owner's queued writes to this thread, shown in place while offline.
  List<ThreadMessageItem> _queuedMessages(List<OutboxEntry> outbox) {
    final items = <ThreadMessageItem>[];
    for (final entry in outbox) {
      if (entry.method != 'POST' || entry.path != _messagesPath) {
        continue;
      }
      final raw = entry.body;
      if (raw is! String) {
        continue;
      }
      String? body;
      try {
        final decoded = jsonDecode(raw);
        if (decoded is Map && decoded['body'] is String) {
          body = decoded['body'] as String;
        }
      } on FormatException {
        continue;
      }
      if (body == null || body.isEmpty) {
        continue;
      }
      items.add(
        ThreadMessageItem(
          message: ThreadMessageEntity(
            id: 'queued-${entry.id}',
            threadId: threadId,
            senderType: 'human',
            senderUserId: _currentUserId,
            body: body,
            disclosureLabel: '',
            status: 'sent',
            createdAt: entry.createdAt,
          ),
        ),
      );
    }
    return items;
  }

  /// EVT-024 and EVT-025 for each new hold, including a message the owner
  /// just sent that the delivery gate withheld (FEAT-011).
  void _emitHolds(Iterable<ThreadMessageItem> messages) {
    final telemetry = ref.read(telemetryClientProvider);
    var selfHarm = false;
    for (final item in messages) {
      final hold = item.hold;
      if (hold == null || hold.status == 'cleared') {
        continue;
      }
      if (hold.category == 'self_harm') {
        selfHarm = true;
      }
      if (!_seenHoldIds.add(hold.id)) {
        continue;
      }
      final category = reportCategoryForHold(hold.category);
      if (category != null) {
        telemetry.track(
          TelemetryEvents.safetyFlagRaised,
          properties: {'category': category, 'status': hold.status},
        );
      }
    }
    if (selfHarm && !_crisisSent) {
      _crisisSent = true;
      telemetry.track(
        TelemetryEvents.crisisResourceShown,
        properties: {'category': 'self_harm'},
      );
    }
  }

  /// Emits the Screen 8 events once per observed change
  /// (`docs/Umbra/analytics.md` EVT-010–012, EVT-024, EVT-025, EVT-028, EVT-044).
  void _emitFirstView(ThreadData data) {
    final telemetry = ref.read(telemetryClientProvider);
    final kind = data.thread.kind;

    if (!_disclosureSent) {
      _disclosureSent = true;
      telemetry.track(
        TelemetryEvents.disclosureRendered,
        properties: {'kind': kind},
      );
    }

    final deliveredShadow = [
      for (final item in chronologicalThreadMessages(data.messages))
        if (item.message.senderType == 'shadow' &&
            item.message.status == 'delivered')
          item.message,
    ];
    if (!_shadowScanDone) {
      _shadowScanDone = true;
      for (final message in deliveredShadow) {
        _seenShadowMessageIds.add(message.id);
      }
      if (deliveredShadow.isNotEmpty) {
        telemetry.track(
          TelemetryEvents.shadowMessageSent,
          properties: {'kind': kind},
        );
      }
    } else {
      for (final message in deliveredShadow) {
        if (_seenShadowMessageIds.add(message.id)) {
          telemetry.track(
            TelemetryEvents.shadowMessageSent,
            properties: {'kind': kind},
          );
        }
      }
    }

    _emitHolds(data.messages);
    _emitProposalShown(data);
    _emitSpawnedOutcome(data);

    if (data.thread.status == 'closed' &&
        !data.consentEnded &&
        !data.friendshipEnded &&
        !_resolvedSent) {
      _resolvedSent = true;
      telemetry.track(
        TelemetryEvents.threadResolved,
        properties: {'kind': kind},
      );
    }
  }
}

/// The latest report the viewer filed on this thread (Screen 8).
ThreadReportEntity? latestReportForThread(
  Iterable<ThreadReportEntity> reports,
  String threadId,
) {
  final matched = [
    for (final report in reports)
      if (report.threadId == threadId) report,
  ];
  if (matched.isEmpty) {
    return null;
  }
  matched.sort((first, second) => second.createdAt.compareTo(first.createdAt));
  return matched.first;
}

/// Pending approvals carried by the threads confirmed proposals opened,
/// soonest expiry first (Screen 8 Approval card, Flow 12).
///
/// The row is surfaced only while the approval is pending and before its
/// expiry; an expired approval drops out and the spawned card stays.
List<ThreadApprovalListItem> spawnedApprovalsFor(
  Iterable<ThreadApprovalListItem> items,
  Iterable<ThreadProposalCardEntity> proposals,
  DateTime now,
) {
  final spawnedIds = {
    for (final card in proposals)
      if (card.spawned) card.thread!.id,
  };
  if (spawnedIds.isEmpty) {
    return const [];
  }
  final matched = [
    for (final item in items)
      if (item.approval.status == 'pending' &&
          item.approval.expiresAt.isAfter(now) &&
          spawnedIds.contains(item.action.threadId))
        item,
  ];
  matched.sort(
    (first, second) =>
        first.approval.expiresAt.compareTo(second.approval.expiresAt),
  );
  return matched;
}

class _Read<T> {
  const _Read({this.value, this.failed = false});

  final T? value;
  final bool failed;
}

/// The Screen 8 controller, one instance per thread route.
final threadControllerProvider = AsyncNotifierProvider.autoDispose
    .family<ThreadController, ThreadData, String>(
      ThreadController.new,
      // The screen owns its retry control; an automatic provider retry would
      // hide the declared inline error behind a loading skeleton.
      retry: (retryCount, error) => null,
    );
