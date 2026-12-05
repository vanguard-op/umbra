import 'package:freezed_annotation/freezed_annotation.dart';

part 'home_models.freezed.dart';
part 'home_models.g.dart';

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

/// The other party in a thread row (C-001 UserSummary).
@freezed
abstract class UserSummary with _$UserSummary {
  const factory UserSummary({required String id, required String displayName}) =
      _UserSummary;

  factory UserSummary.fromJson(Map<String, Object?> json) =>
      _$UserSummaryFromJson(json);
}

/// One message in a thread with its delivery state (C-001 Message).
@freezed
abstract class ThreadMessage with _$ThreadMessage {
  const factory ThreadMessage({
    required String id,
    required String threadId,
    required String senderType,
    String? senderUserId,
    String? senderShadowId,
    required String body,
    required String disclosureLabel,
    required String status,
    required DateTime createdAt,
  }) = _ThreadMessage;

  factory ThreadMessage.fromJson(Map<String, Object?> json) =>
      _$ThreadMessageFromJson(json);
}

/// One thread row with its counterpart, last message, and the waiting flag
/// (C-001 ThreadListItem, Screens 6 and 7).
@freezed
abstract class ThreadListItem with _$ThreadListItem {
  const factory ThreadListItem({
    required ThreadEntity thread,
    UserSummary? counterpart,
    ThreadMessage? lastMessage,
    required bool waitingForOwner,
  }) = _ThreadListItem;

  factory ThreadListItem.fromJson(Map<String, Object?> json) =>
      _$ThreadListItemFromJson(json);
}

/// A cursor page of thread rows (C-001 ThreadPage).
@freezed
abstract class ThreadPage with _$ThreadPage {
  const factory ThreadPage({
    required List<ThreadListItem> items,
    String? nextCursor,
  }) = _ThreadPage;

  factory ThreadPage.fromJson(Map<String, Object?> json) =>
      _$ThreadPageFromJson(json);
}

/// One owner decision required before an action may run (C-001 Approval).
@freezed
abstract class ApprovalEntity with _$ApprovalEntity {
  const factory ApprovalEntity({
    required String id,
    required String actionId,
    required String ownerUserId,
    required String status,
    String? note,
    required DateTime createdAt,
    required DateTime expiresAt,
    DateTime? decidedAt,
  }) = _ApprovalEntity;

  factory ApprovalEntity.fromJson(Map<String, Object?> json) =>
      _$ApprovalEntityFromJson(json);
}

/// One proposed or executed action a shadow takes on the owner's behalf
/// (C-001 Action).
@freezed
abstract class ActionEntity with _$ActionEntity {
  const factory ActionEntity({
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
  }) = _ActionEntity;

  factory ActionEntity.fromJson(Map<String, Object?> json) =>
      _$ActionEntityFromJson(json);
}

/// One approval with the action it gates (C-001 ApprovalListItem, Screen 6).
@freezed
abstract class ApprovalListItem with _$ApprovalListItem {
  const factory ApprovalListItem({
    required ApprovalEntity approval,
    required ActionEntity action,
  }) = _ApprovalListItem;

  factory ApprovalListItem.fromJson(Map<String, Object?> json) =>
      _$ApprovalListItemFromJson(json);
}

/// A cursor page of approvals (C-001 ApprovalPage).
@freezed
abstract class ApprovalPage with _$ApprovalPage {
  const factory ApprovalPage({
    required List<ApprovalListItem> items,
    String? nextCursor,
  }) = _ApprovalPage;

  factory ApprovalPage.fromJson(Map<String, Object?> json) =>
      _$ApprovalPageFromJson(json);
}
