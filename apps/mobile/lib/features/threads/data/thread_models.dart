import 'package:freezed_annotation/freezed_annotation.dart';

import '../../../core/api/api_failure.dart';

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
    required String disclosureState,
    required DateTime createdAt,
    required DateTime lastMessageAt,
  }) = _ThreadEntity;

  factory ThreadEntity.fromJson(Map<String, Object?> json) =>
      _$ThreadEntityFromJson(json);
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
    required String status,
    required String modelVersion,
    required DateTime createdAt,
  }) = _ThreadShadow;

  factory ThreadShadow.fromJson(Map<String, Object?> json) =>
      _$ThreadShadowFromJson(json);
}

/// The thread and the projections its header needs (C-001 ThreadDetail).
@freezed
abstract class ThreadDetailEntity with _$ThreadDetailEntity {
  const factory ThreadDetailEntity({
    required ThreadEntity thread,
    required List<ThreadParticipantEntity> participants,
    required List<ThreadUserSummary> users,
    required List<ThreadShadow> shadows,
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
    required this.offline,
    required this.consentEnded,
    required this.takenOver,
    this.pendingMessageIds = const {},
    this.queuedMessageIds = const {},
    this.approvalQueued = false,
    this.replayFailure,
  });

  final ThreadDetailEntity detail;
  final List<ThreadMessageItem> messages;
  final ThreadApprovalListItem? approval;
  final ThreadApprovalDecision? decision;
  final ThreadFriendship? friendship;
  final bool offline;
  final bool consentEnded;
  final bool takenOver;
  final Set<String> pendingMessageIds;
  final Set<String> queuedMessageIds;
  final bool approvalQueued;

  /// A rejected replay for a write this screen owns, so the failure surfaces
  /// where the owner made the change.
  final ApiFailure? replayFailure;

  ThreadEntity get thread => detail.thread;

  ThreadData copyWith({
    ThreadDetailEntity? detail,
    List<ThreadMessageItem>? messages,
    ThreadApprovalListItem? approval,
    ThreadApprovalDecision? decision,
    ThreadFriendship? friendship,
    bool? offline,
    bool? consentEnded,
    bool? takenOver,
    Set<String>? pendingMessageIds,
    Set<String>? queuedMessageIds,
    bool? approvalQueued,
    ApiFailure? replayFailure,
  }) {
    return ThreadData(
      detail: detail ?? this.detail,
      messages: messages ?? this.messages,
      approval: approval ?? this.approval,
      decision: decision ?? this.decision,
      friendship: friendship ?? this.friendship,
      offline: offline ?? this.offline,
      consentEnded: consentEnded ?? this.consentEnded,
      takenOver: takenOver ?? this.takenOver,
      pendingMessageIds: pendingMessageIds ?? this.pendingMessageIds,
      queuedMessageIds: queuedMessageIds ?? this.queuedMessageIds,
      approvalQueued: approvalQueued ?? this.approvalQueued,
      replayFailure: replayFailure ?? this.replayFailure,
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
  });

  final ThreadDetailEntity detail;
  final List<ThreadMessageItem> messages;
  final ThreadApprovalListItem? approval;
  final ThreadFriendship? friendship;

  Map<String, Object?> toJson() => {
    'detail': detail.toJson(),
    'messages': [for (final item in messages) item.toJson()],
    if (approval != null) 'approval': approval!.toJson(),
    if (friendship != null) 'friendship': friendship!.toJson(),
  };
}
