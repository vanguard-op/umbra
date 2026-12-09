import 'package:freezed_annotation/freezed_annotation.dart';

import '../../../core/api/api_failure.dart';
import '../../memory/data/memory_models.dart';
import '../../settings/data/voice_models.dart';

part 'thread_models.freezed.dart';
part 'thread_models.g.dart';

/// One conversation between two shadows or between an owner and a shadow
/// (`docs/Umbra/schema.md` Thread, C-001).
@freezed
abstract class ThreadEntity with _$ThreadEntity {
  const factory ThreadEntity({
    required String id,
    required String kind,
    required String status,
    // C-001 revision 14. The server always sends the list; the default keeps
    // a snapshot written before the property existed readable, where the
    // status is the only pause signal left.
    @Default(<String>[]) List<String> pauseCauses,
    String? pausedByUserId,
    DateTime? pausedAt,
    required String disclosureState,
    required DateTime createdAt,
    required DateTime lastMessageAt,
  }) = _ThreadEntity;

  factory ThreadEntity.fromJson(Map<String, Object?> json) =>
      _$ThreadEntityFromJson(json);
}

/// Every cause holding the thread (C-001 revision 14). A thread recorded as
/// paused before the property existed reads as carrying the safety cause, so
/// Screen 8's notice and Screen 7's row still explain the pause.
extension ThreadPauseCauses on ThreadEntity {
  Set<String> get effectivePauseCauses {
    if (pauseCauses.isNotEmpty) {
      return pauseCauses.toSet();
    }
    return status == 'paused' ? const {'safety'} : const {};
  }
}

/// A participant row that says why a person is in the thread (C-001
/// ThreadDetail).
@freezed
abstract class ThreadParticipantEntity with _$ThreadParticipantEntity {
  const factory ThreadParticipantEntity({
    required String id,
    required String threadId,
    required String userId,
    required String role,
    required DateTime joinedAt,
  }) = _ThreadParticipantEntity;

  factory ThreadParticipantEntity.fromJson(Map<String, Object?> json) =>
      _$ThreadParticipantEntityFromJson(json);
}

/// The minimum User projection a thread header reads (C-001 UserSummary).
@freezed
abstract class ThreadUserSummary with _$ThreadUserSummary {
  const factory ThreadUserSummary({
    required String id,
    required String displayName,
  }) = _ThreadUserSummary;

  factory ThreadUserSummary.fromJson(Map<String, Object?> json) =>
      _$ThreadUserSummaryFromJson(json);
}

/// One shadow in a thread, used to decide whose agent a message belongs to
/// (C-001 Shadow).
@freezed
abstract class ThreadShadow with _$ThreadShadow {
  const factory ThreadShadow({
    required String id,
    required String userId,
    required String name,
    required String tone,
    // C-001 revision 16. The defaults keep a snapshot written before the voice
    // adjustment fields existed readable, where only the preset survives.
    @Default('neutral') String formality,
    @Default('balanced') String replyLength,
    @Default('sparing') String emojiUse,
    required String status,
    required String modelVersion,
    required DateTime createdAt,
  }) = _ThreadShadow;

  factory ThreadShadow.fromJson(Map<String, Object?> json) =>
      _$ThreadShadowFromJson(json);
}

extension ThreadShadowVoice on ThreadShadow {
  /// The shadow's voice in the shape the shared controls and labels read.
  VoiceSettings get voice => VoiceSettings(
    tone: tone,
    formality: formality,
    replyLength: replyLength,
    emojiUse: emojiUse,
  );
}

/// One thread the owner's shadow proposes to open with a friend
/// (C-001 ThreadProposal, Screen 8; FEAT-004, Flow 12).
@freezed
abstract class ThreadProposalEntity with _$ThreadProposalEntity {
  const factory ThreadProposalEntity({
    required String id,
    required String ownerUserId,
    required String friendshipId,
    required String recipientUserId,
    required String draftBody,
    required String status,
    String? threadId,
    required DateTime createdAt,
    DateTime? decidedAt,
  }) = _ThreadProposalEntity;

  factory ThreadProposalEntity.fromJson(Map<String, Object?> json) =>
      _$ThreadProposalEntityFromJson(json);
}

/// A proposal with the friend, live consent, policy decision, and any spawned
/// thread Screen 8 renders (C-001 ThreadProposalCard revision 21).
///
/// The card is transport-only: it carries the friend summary and the current
/// consent so the screen decides Send, Edit, Cancel, or the policy-blocked
/// state without a second request.
@freezed
abstract class ThreadProposalCardEntity with _$ThreadProposalCardEntity {
  const factory ThreadProposalCardEntity({
    required ThreadProposalEntity proposal,
    required ThreadUserSummary recipient,
    required String shadowConsent,
    required bool policyBlocked,
    String? policyReason,
    ThreadEntity? thread,
  }) = _ThreadProposalCardEntity;

  factory ThreadProposalCardEntity.fromJson(Map<String, Object?> json) =>
      _$ThreadProposalCardEntityFromJson(json);
}

extension ThreadProposalState on ThreadProposalCardEntity {
  /// The owner still has to send, edit, or cancel this proposal
  /// (Screen 8 Thread proposal card Proposed).
  bool get waitsForOwner => proposal.status == 'proposed';

  /// Contact is not permitted, so Send is disabled and the card says why
  /// (Screen 8 Thread proposal card Consent none).
  bool get consentNone => shadowConsent == 'none';

  /// A policy rule blocks contact, so only Cancel remains
  /// (Screen 8 Thread proposal card Policy blocked).
  bool get blocked => policyBlocked;

  /// The confirmed proposal opened this thread
  /// (Screen 8 Spawned thread card).
  bool get spawned => proposal.status == 'confirmed' && thread != null;
}

/// The confirmation a sent proposal returns: the proposal, the thread it
/// opened, and the draft as its first agent message (C-001
/// ThreadProposalSendResult revision 21).
@freezed
abstract class ThreadProposalSendResult with _$ThreadProposalSendResult {
  const factory ThreadProposalSendResult({
    required ThreadProposalEntity proposal,
    required ThreadEntity thread,
    required ThreadMessageEntity message,
  }) = _ThreadProposalSendResult;

  factory ThreadProposalSendResult.fromJson(Map<String, Object?> json) =>
      _$ThreadProposalSendResultFromJson(json);
}

/// The thread and the projections its header needs (C-001 ThreadDetail).
@freezed
abstract class ThreadDetailEntity with _$ThreadDetailEntity {
  const factory ThreadDetailEntity({
    required ThreadEntity thread,
    required List<ThreadParticipantEntity> participants,
    required List<ThreadUserSummary> users,
    required List<ThreadShadow> shadows,
    // C-001 revision 21. Present only on the owner-shadow conversation and
    // absent on a friend thread; the default keeps an older snapshot readable.
    @Default(<ThreadProposalCardEntity>[]) List<ThreadProposalCardEntity> proposals,
  }) = _ThreadDetailEntity;

  factory ThreadDetailEntity.fromJson(Map<String, Object?> json) =>
      _$ThreadDetailEntityFromJson(json);
}

/// One message in a thread (C-001 Message).
@freezed
abstract class ThreadMessageEntity with _$ThreadMessageEntity {
  const factory ThreadMessageEntity({
    required String id,
    required String threadId,
    required String senderType,
    String? senderUserId,
    String? senderShadowId,
    required String body,
    required String disclosureLabel,
    required String status,
    // C-001 revision 15. Null on a message that is not an owner-shadow reply,
    // on a turn that ran no extraction, and on a reply recorded before the
    // outcome existed.
    String? memoryOutcome,
    required DateTime createdAt,
  }) = _ThreadMessageEntity;

  factory ThreadMessageEntity.fromJson(Map<String, Object?> json) =>
      _$ThreadMessageEntityFromJson(json);
}

/// The sender-facing safety hold on a withheld message (`MessageHoldView` in
/// C-001 revision 8; reviewer identity is deliberately absent).
@freezed
abstract class ThreadMessageHold with _$ThreadMessageHold {
  const factory ThreadMessageHold({
    required String id,
    required String messageId,
    required String category,
    double? severity,
    required String reason,
    required String status,
    DateTime? reviewedAt,
    required DateTime createdAt,
  }) = _ThreadMessageHold;

  factory ThreadMessageHold.fromJson(Map<String, Object?> json) =>
      _$ThreadMessageHoldFromJson(json);
}

/// One message paired with the hold that withheld it (C-001 ThreadMessage).
@freezed
abstract class ThreadMessageItem with _$ThreadMessageItem {
  const factory ThreadMessageItem({
    required ThreadMessageEntity message,
    ThreadMessageHold? hold,
  }) = _ThreadMessageItem;

  factory ThreadMessageItem.fromJson(Map<String, Object?> json) =>
      _$ThreadMessageItemFromJson(json);
}

/// A cursor page of thread history, newest first (C-001 MessagePage).
@freezed
abstract class ThreadMessagePage with _$ThreadMessagePage {
  const factory ThreadMessagePage({
    required List<ThreadMessageItem> items,
    String? nextCursor,
  }) = _ThreadMessagePage;

  factory ThreadMessagePage.fromJson(Map<String, Object?> json) =>
      _$ThreadMessagePageFromJson(json);
}

/// One approval with the action it gates (C-001 ApprovalListItem).
@freezed
abstract class ThreadApproval with _$ThreadApproval {
  const factory ThreadApproval({
    required String id,
    required String actionId,
    required String ownerUserId,
    required String status,
    String? note,
    required DateTime createdAt,
    required DateTime expiresAt,
    DateTime? decidedAt,
  }) = _ThreadApproval;

  factory ThreadApproval.fromJson(Map<String, Object?> json) =>
      _$ThreadApprovalFromJson(json);
}

/// One proposed or executed action (C-001 Action).
@freezed
abstract class ThreadAction with _$ThreadAction {
  const factory ThreadAction({
    required String id,
    required String threadId,
    required String actorShadowId,
    required String ownerUserId,
    required String category,
    required String targetService,
    required String description,
    required String riskLevel,
    required String status,
    required bool reversible,
    required int costCents,
    String? externalReference,
    required DateTime createdAt,
    DateTime? executedAt,
  }) = _ThreadAction;

  factory ThreadAction.fromJson(Map<String, Object?> json) =>
      _$ThreadActionFromJson(json);
}

/// One pending decision with its proposed action (C-001 ApprovalListItem).
@freezed
abstract class ThreadApprovalListItem with _$ThreadApprovalListItem {
  const factory ThreadApprovalListItem({
    required ThreadApproval approval,
    required ThreadAction action,
  }) = _ThreadApprovalListItem;

  factory ThreadApprovalListItem.fromJson(Map<String, Object?> json) =>
      _$ThreadApprovalListItemFromJson(json);
}

/// A cursor page of approvals (C-001 ApprovalPage).
@freezed
abstract class ThreadApprovalPage with _$ThreadApprovalPage {
  const factory ThreadApprovalPage({
    required List<ThreadApprovalListItem> items,
    String? nextCursor,
  }) = _ThreadApprovalPage;

  factory ThreadApprovalPage.fromJson(Map<String, Object?> json) =>
      _$ThreadApprovalPageFromJson(json);
}

/// The fields an approved decision may change (C-001 ApprovalActionEdits).
@immutable
class ApprovalActionEdits {
  const ApprovalActionEdits({this.description, this.costCents});

  final String? description;
  final int? costCents;

  Map<String, Object?> toJson() => {
    if (description != null) 'description': description,
    if (costCents != null) 'costCents': costCents,
  };
}

/// The recorded decision and both action versions when the owner edited it
/// (C-001 ApprovalDecision).
@freezed
abstract class ThreadApprovalDecision with _$ThreadApprovalDecision {
  const factory ThreadApprovalDecision({
    required ThreadApproval approval,
    required ThreadAction action,
    ThreadAction? previousAction,
  }) = _ThreadApprovalDecision;

  factory ThreadApprovalDecision.fromJson(Map<String, Object?> json) =>
      _$ThreadApprovalDecisionFromJson(json);
}

/// One friendship and the consent it carries (C-001 Friendship).
@freezed
abstract class ThreadFriendship with _$ThreadFriendship {
  const factory ThreadFriendship({
    required String id,
    required String requesterId,
    required String addresseeId,
    required String status,
    required String shadowConsent,
    required DateTime createdAt,
    DateTime? respondedAt,
  }) = _ThreadFriendship;

  factory ThreadFriendship.fromJson(Map<String, Object?> json) =>
      _$ThreadFriendshipFromJson(json);
}

/// One friendship with the other party's display name (C-001
/// FriendshipListItem).
@freezed
abstract class ThreadFriendshipItem with _$ThreadFriendshipItem {
  const factory ThreadFriendshipItem({
    required ThreadFriendship friendship,
    required ThreadUserSummary counterpart,
  }) = _ThreadFriendshipItem;

  factory ThreadFriendshipItem.fromJson(Map<String, Object?> json) =>
      _$ThreadFriendshipItemFromJson(json);
}

/// A cursor page of friendships (C-001 FriendshipPage).
@freezed
abstract class ThreadFriendshipPage with _$ThreadFriendshipPage {
  const factory ThreadFriendshipPage({
    required List<ThreadFriendshipItem> items,
    String? nextCursor,
  }) = _ThreadFriendshipPage;

  factory ThreadFriendshipPage.fromJson(Map<String, Object?> json) =>
      _$ThreadFriendshipPageFromJson(json);
}

/// The report a filed case returns (C-001 Report).
@freezed
abstract class ThreadReportEntity with _$ThreadReportEntity {
  const factory ThreadReportEntity({
    required String id,
    String? reporterUserId,
    String? reporterRef,
    required String source,
    required String category,
    required String detail,
    required String status,
    String? holdId,
    String? threadId,
    String? messageId,
    required DateTime createdAt,
    DateTime? resolvedAt,
  }) = _ThreadReportEntity;

  factory ThreadReportEntity.fromJson(Map<String, Object?> json) =>
      _$ThreadReportEntityFromJson(json);
}

/// A cursor page of the viewer's filed reports (C-001 ReportPage).
@immutable
class ThreadReportPage {
  const ThreadReportPage({required this.items, this.nextCursor});

  final List<ThreadReportEntity> items;
  final String? nextCursor;

  factory ThreadReportPage.fromJson(Map<String, Object?> json) {
    final items = json['items'];
    if (items is! List) {
      throw const FormatException('items is not a list.');
    }
    final nextCursor = json['nextCursor'];
    return ThreadReportPage(
      items: [
        for (final item in items)
          if (item is Map)
            ThreadReportEntity.fromJson(
              item.map((key, value) => MapEntry(key.toString(), value)),
            )
          else
            throw const FormatException('a report item is not an object.'),
      ],
      nextCursor: nextCursor is String ? nextCursor : null,
    );
  }
}

/// One person's block against another person, covering both the person and
/// their shadow (C-001 Block, FEAT-010).
@immutable
class ThreadBlockEntity {
  const ThreadBlockEntity({
    required this.id,
    required this.userId,
    required this.blockedUserId,
    required this.createdAt,
  });

  final String id;
  final String userId;
  final String blockedUserId;
  final DateTime createdAt;

  factory ThreadBlockEntity.fromJson(Map<String, Object?> json) {
    final id = json['id'];
    final userId = json['userId'];
    final blockedUserId = json['blockedUserId'];
    final createdAt = json['createdAt'];
    if (id is! String ||
        userId is! String ||
        blockedUserId is! String ||
        createdAt is! String) {
      throw const FormatException('A block is missing a required field.');
    }
    final parsed = DateTime.tryParse(createdAt);
    if (parsed == null) {
      throw const FormatException('createdAt is not a valid date-time.');
    }
    return ThreadBlockEntity(
      id: id,
      userId: userId,
      blockedUserId: blockedUserId,
      createdAt: parsed,
    );
  }

  Map<String, Object?> toJson() => {
    'id': id,
    'userId': userId,
    'blockedUserId': blockedUserId,
    'createdAt': createdAt.toUtc().toIso8601String(),
  };
}

/// A cursor page of the owner's blocks (C-001 BlockPage).
@immutable
class ThreadBlockPage {
  const ThreadBlockPage({required this.items, this.nextCursor});

  final List<ThreadBlockEntity> items;
  final String? nextCursor;

  Map<String, Object?> toJson() => {
    'items': [for (final block in items) block.toJson()],
    'nextCursor': nextCursor,
  };

  factory ThreadBlockPage.fromJson(Map<String, Object?> json) {
    final items = json['items'];
    if (items is! List) {
      throw const FormatException('items is not a list.');
    }
    final nextCursor = json['nextCursor'];
    return ThreadBlockPage(
      items: [
        for (final item in items)
          if (item is Map)
            ThreadBlockEntity.fromJson(
              item.map((key, value) => MapEntry(key.toString(), value)),
            )
          else
            throw const FormatException('a block item is not an object.'),
      ],
      nextCursor: nextCursor is String ? nextCursor : null,
    );
  }
}

/// The read the Thread screen renders, including the offline copy and the
/// locally optimistic state (Screen 8).
@immutable
class ThreadData {
  const ThreadData({
    required this.detail,
    required this.messages,
    required this.approval,
    required this.decision,
    required this.friendship,
    this.voiceOverride,
    required this.offline,
    required this.consentEnded,
    this.friendshipEnded = false,
    required this.takenOver,
    this.pendingMessageIds = const {},
    this.queuedMessageIds = const {},
    this.approvalQueued = false,
    this.replayFailure,
    this.report,
    this.reportFailed = false,
    this.block,
    this.contactUnavailable = false,
    this.contactStateFailed = false,
    this.proposal,
    this.remembered,
    this.proposals = const [],
    this.spawnedApprovals = const [],
  });

  final ThreadDetailEntity detail;
  final List<ThreadMessageItem> messages;
  final ThreadApprovalListItem? approval;
  final ThreadApprovalDecision? decision;
  final ThreadFriendship? friendship;

  /// The caller's voice override for the friendship behind this thread, or
  /// null when the friend follows the shadow voice (C-001 FriendshipVoice,
  /// Screen 8 Voice indicator).
  final VoiceSettings? voiceOverride;
  final bool offline;

  /// Shadow consent is none, so contact ended without the friendship being
  /// removed (Screen 8 Consent ended, FEAT-010).
  final bool consentEnded;

  /// The friendship behind the thread was revoked, so the conversation stays
  /// readable but no contact control remains (Screen 8 Ended, FEAT-003).
  final bool friendshipEnded;
  final bool takenOver;
  final Set<String> pendingMessageIds;
  final Set<String> queuedMessageIds;
  final bool approvalQueued;

  /// A rejected replay for a write this screen owns, so the failure surfaces
  /// where the owner made the change.
  final ApiFailure? replayFailure;

  /// The latest report this viewer filed on this thread (C-001 Report).
  final ThreadReportEntity? report;

  /// The report status read failed; the notice retries without taking the
  /// conversation away (Screen 8 Report status notice Error).
  final bool reportFailed;

  /// The viewer's own block of the other person, when one exists (FEAT-010).
  final ThreadBlockEntity? block;

  /// The other person blocked the viewer: the thread is read-only with no
  /// block label (Screen 8 Unavailable, FEAT-010).
  final bool contactUnavailable;

  /// The friendship or block read behind the shadow profile failed, so the
  /// sheet can still name the shadow and owner but must offer no contact
  /// action until a retry succeeds (Screen 8 Shadow profile Error, FEAT-009).
  final bool contactStateFailed;

  /// The memory the shadow proposes to keep from the latest owner statement
  /// (C-001 ShadowMemory, Screen 8 Memory proposal, FEAT-002).
  final ShadowMemory? proposal;

  /// The proposal the owner confirmed in this session, so the card keeps its
  /// Saved state until the screen leaves (Screen 8 Memory proposal Saved).
  final ShadowMemory? remembered;

  /// The owner's thread proposals in the owner-shadow conversation, newest
  /// first (C-001 revision 21; Screen 8 Thread proposal card, Spawned thread
  /// card).
  final List<ThreadProposalCardEntity> proposals;

  /// Pending approvals carried by spawned threads, soonest expiry first
  /// (Screen 8 Approval card surfaced in the owner-shadow conversation).
  final List<ThreadApprovalListItem> spawnedApprovals;

  /// The proposals still waiting for the owner's decision
  /// (Screen 8 Thread proposal card Proposed).
  List<ThreadProposalCardEntity> get proposedThreadProposals => [
    for (final card in proposals)
      if (card.waitsForOwner) card,
  ];

  /// The proposals that opened a friend thread
  /// (Screen 8 Spawned thread card).
  List<ThreadProposalCardEntity> get spawnedThreadProposals => [
    for (final card in proposals)
      if (card.spawned) card,
  ];

  /// The newest message when it is the delivered shadow reply the memory
  /// region follows (Screen 8 Memory proposal, Not saved, Limited; FEAT-002).
  ThreadMessageEntity? get memoryReply {
    ThreadMessageItem? newest;
    for (final item in messages) {
      final message = item.message;
      if (newest == null ||
          message.createdAt.isAfter(newest.message.createdAt) ||
          (message.createdAt == newest.message.createdAt &&
              message.id.compareTo(newest.message.id) > 0)) {
        newest = item;
      }
    }
    final message = newest?.message;
    if (message == null ||
        message.senderType != 'shadow' ||
        message.status == 'held' ||
        message.status == 'blocked') {
      return null;
    }
    return message;
  }

  /// What the shadow did with the statement the reply answers (C-001
  /// revision 15). The memory region renders from this value alone and never
  /// infers an outcome from the memory list or a failed memory read.
  String? get memoryOutcome => memoryReply?.memoryOutcome;

  /// The proposal card shows only when the reply reports a proposed memory
  /// (Screen 8 Memory proposal, FEAT-002).
  ShadowMemory? get memoryProposal =>
      memoryOutcome == 'proposed' ? proposal : null;

  /// The reply found nothing durable to keep (Screen 8 Not saved, FEAT-002).
  bool get notSaved => memoryOutcome == 'nothing_extracted';

  /// The memory store was unavailable for this reply (Screen 8 Limited,
  /// FEAT-002).
  bool get memoryLimited => memoryOutcome == 'limited';

  ThreadEntity get thread => detail.thread;

  bool get isOwnerShadow => thread.kind == 'owner_shadow';

  bool get readOnly =>
      thread.status == 'closed' ||
      consentEnded ||
      friendshipEnded ||
      block != null ||
      contactUnavailable;

  ThreadData copyWith({
    ThreadDetailEntity? detail,
    List<ThreadMessageItem>? messages,
    ThreadApprovalListItem? approval,
    ThreadApprovalDecision? decision,
    Object? friendship = _unset,
    Object? voiceOverride = _unset,
    bool? offline,
    bool? consentEnded,
    bool? friendshipEnded,
    bool? takenOver,
    Set<String>? pendingMessageIds,
    Set<String>? queuedMessageIds,
    bool? approvalQueued,
    ApiFailure? replayFailure,
    Object? report = _unset,
    bool? reportFailed,
    Object? block = _unset,
    bool? contactUnavailable,
    bool? contactStateFailed,
    Object? proposal = _unset,
    Object? remembered = _unset,
    List<ThreadProposalCardEntity>? proposals,
    List<ThreadApprovalListItem>? spawnedApprovals,
  }) {
    return ThreadData(
      detail: detail ?? this.detail,
      messages: messages ?? this.messages,
      approval: approval ?? this.approval,
      decision: decision ?? this.decision,
      friendship: identical(friendship, _unset)
          ? this.friendship
          : friendship as ThreadFriendship?,
      voiceOverride: identical(voiceOverride, _unset)
          ? this.voiceOverride
          : voiceOverride as VoiceSettings?,
      offline: offline ?? this.offline,
      consentEnded: consentEnded ?? this.consentEnded,
      friendshipEnded: friendshipEnded ?? this.friendshipEnded,
      takenOver: takenOver ?? this.takenOver,
      pendingMessageIds: pendingMessageIds ?? this.pendingMessageIds,
      queuedMessageIds: queuedMessageIds ?? this.queuedMessageIds,
      approvalQueued: approvalQueued ?? this.approvalQueued,
      replayFailure: replayFailure ?? this.replayFailure,
      report: identical(report, _unset)
          ? this.report
          : report as ThreadReportEntity?,
      reportFailed: reportFailed ?? this.reportFailed,
      block: identical(block, _unset)
          ? this.block
          : block as ThreadBlockEntity?,
      contactUnavailable: contactUnavailable ?? this.contactUnavailable,
      contactStateFailed: contactStateFailed ?? this.contactStateFailed,
      proposal: identical(proposal, _unset)
          ? this.proposal
          : proposal as ShadowMemory?,
      remembered: identical(remembered, _unset)
          ? this.remembered
          : remembered as ShadowMemory?,
      proposals: proposals ?? this.proposals,
      spawnedApprovals: spawnedApprovals ?? this.spawnedApprovals,
    );
  }
}

/// The cached read a thread renders while offline (Screen 8 Offline).
@immutable
class ThreadSnapshot {
  const ThreadSnapshot({
    required this.detail,
    required this.messages,
    this.approval,
    this.friendship,
    this.voiceOverride,
    this.block,
    this.report,
    this.proposals = const [],
    this.spawnedApprovals = const [],
  });

  final ThreadDetailEntity detail;
  final List<ThreadMessageItem> messages;
  final ThreadApprovalListItem? approval;
  final ThreadFriendship? friendship;
  final VoiceSettings? voiceOverride;
  final ThreadBlockEntity? block;
  final ThreadReportEntity? report;
  final List<ThreadProposalCardEntity> proposals;
  final List<ThreadApprovalListItem> spawnedApprovals;

  Map<String, Object?> toJson() => {
    'detail': detail.toJson(),
    'messages': [for (final item in messages) item.toJson()],
    if (approval != null) 'approval': approval!.toJson(),
    if (friendship != null) 'friendship': friendship!.toJson(),
    if (voiceOverride != null) 'voiceOverride': voiceOverride!.toJson(),
    if (block != null) 'block': block!.toJson(),
    if (report != null) 'report': report!.toJson(),
    if (proposals.isNotEmpty)
      'proposals': [for (final card in proposals) card.toJson()],
    if (spawnedApprovals.isNotEmpty)
      'spawnedApprovals': [
        for (final item in spawnedApprovals) item.toJson(),
      ],
  };
}

/// Distinguishes an omitted copyWith argument from an explicit null.
const Object _unset = Object();
