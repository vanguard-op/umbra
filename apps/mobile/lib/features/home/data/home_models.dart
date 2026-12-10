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
    // C-001 revision 14. The server always sends the list; the default keeps
    // a cached page written before the property existed readable, where the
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

/// The owner's own shadow, as far as Home needs to name it (C-001
/// `GET /v1/shadows/me`, Screen 6 Your shadow card).
///
/// Home only paints the name, so this projection keeps the identifier and the
/// display name and ignores the voice and lifecycle fields the card never
/// reads.
class HomeShadow {
  const HomeShadow({required this.id, required this.name});

  final String id;
  final String name;

  factory HomeShadow.fromJson(Map<String, Object?> json) {
    final id = json['id'];
    final name = json['name'];
    if (id is! String || name is! String) {
      throw const FormatException('A shadow is missing a required field.');
    }
    return HomeShadow(id: id, name: name);
  }

  Map<String, Object?> toJson() => {'id': id, 'name': name};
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

/// One message in a thread row with the optional hold that withheld it
/// (C-001 ThreadMessage). The list only needs the message, but the wire shape
/// always wraps it, so the model unwraps the same object the thread screen
/// reads.
@freezed
abstract class ThreadLastMessage with _$ThreadLastMessage {
  const factory ThreadLastMessage({required ThreadMessage message}) =
      _ThreadLastMessage;

  factory ThreadLastMessage.fromJson(Map<String, Object?> json) =>
      _$ThreadLastMessageFromJson(json);
}

/// The decision a waiting thread row names (C-001 PendingDecision,
/// revision 13, FEAT-007, Screen 7).
///
/// It is the transport-only summary of the pending Approval that makes the
/// row wait: an action description, its category, cost, and expiry. The row
/// never receives the message body, recipient, subject, or shared data.
@freezed
abstract class PendingDecision with _$PendingDecision {
  const factory PendingDecision({
    required String approvalId,
    required String actionDescription,
    required String actionCategory,
    required int costCents,
    String? currency,
    required DateTime expiresAt,
  }) = _PendingDecision;

  factory PendingDecision.fromJson(Map<String, Object?> json) =>
      _$PendingDecisionFromJson(json);
}

/// One thread row with its counterpart, last message, and the waiting flag
/// (C-001 ThreadListItem, Screens 6 and 7).
@freezed
abstract class ThreadListItem with _$ThreadListItem {
  const factory ThreadListItem({
    required ThreadEntity thread,
    UserSummary? counterpart,
    ThreadLastMessage? lastMessage,
    required bool waitingForOwner,
    // C-001 revision 13 makes this required and nullable: an absent key is a
    // malformed row, while an explicit null is a thread that does not wait.
    @JsonKey(required: true) required PendingDecision? pendingDecision,
    // C-001 revision 23 adds a transport-only title: the first owner message
    // truncated to 80 characters, null while the session has none. Optional
    // here so a cached page or an older server still reads, and Screen 7's
    // session picker falls back to the New chat label.
    String? title,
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

/// One thread the owner's shadow proposes to open, as Home and Conversations
/// need it (C-001 ThreadProposalCard revision 21; Screen 6 Your shadow card,
/// Screen 7 Shadow row).
///
/// The projection carries only the fields those surfaces name: the proposal's
/// state and draft, the friend's display name, the live consent, and the
/// spawned thread's identifier. The full card is Screen 8's read.
class HomeThreadProposal {
  const HomeThreadProposal({
    required this.id,
    required this.status,
    required this.recipientUserId,
    required this.recipientName,
    required this.draftBody,
    required this.shadowConsent,
    required this.policyBlocked,
    required this.createdAt,
    this.policyReason,
    this.threadId,
    this.decidedAt,
  });

  final String id;
  final String status;
  final String recipientUserId;
  final String recipientName;
  final String draftBody;
  final String shadowConsent;
  final bool policyBlocked;
  final String? policyReason;
  final String? threadId;
  final DateTime createdAt;
  final DateTime? decidedAt;

  bool get waitsForOwner => status == 'proposed';

  factory HomeThreadProposal.fromJson(Map<String, Object?> json) {
    final proposal = json['proposal'];
    final recipient = json['recipient'];
    if (proposal is! Map || recipient is! Map) {
      throw const FormatException('A thread proposal card is incomplete.');
    }
    final proposalMap = _jsonObject(proposal);
    final recipientMap = _jsonObject(recipient);
    final id = proposalMap['id'];
    final status = proposalMap['status'];
    final recipientUserId = proposalMap['recipientUserId'];
    final recipientName = recipientMap['displayName'];
    final draftBody = proposalMap['draftBody'];
    final consent = json['shadowConsent'];
    final policyBlocked = json['policyBlocked'];
    final createdAt = proposalMap['createdAt'];
    if (id is! String ||
        status is! String ||
        recipientUserId is! String ||
        recipientName is! String ||
        draftBody is! String ||
        consent is! String ||
        policyBlocked is! bool ||
        createdAt is! String) {
      throw const FormatException('A thread proposal card is missing a field.');
    }
    final created = DateTime.tryParse(createdAt);
    if (created == null) {
      throw const FormatException('createdAt is not a valid date-time.');
    }
    final decidedAt = proposalMap['decidedAt'];
    final decided = decidedAt is String ? DateTime.tryParse(decidedAt) : null;
    final threadId = proposalMap['threadId'];
    final reason = json['policyReason'];
    return HomeThreadProposal(
      id: id,
      status: status,
      recipientUserId: recipientUserId,
      recipientName: recipientName,
      draftBody: draftBody,
      shadowConsent: consent,
      policyBlocked: policyBlocked,
      policyReason: reason is String ? reason : null,
      threadId: threadId is String ? threadId : null,
      createdAt: created,
      decidedAt: decided,
    );
  }

  Map<String, Object?> toJson() => {
    'proposal': {
      'id': id,
      'status': status,
      'recipientUserId': recipientUserId,
      'draftBody': draftBody,
      'createdAt': createdAt.toUtc().toIso8601String(),
      if (threadId != null) 'threadId': threadId,
      if (decidedAt != null)
        'decidedAt': decidedAt!.toUtc().toIso8601String(),
    },
    'recipient': {'id': recipientUserId, 'displayName': recipientName},
    'shadowConsent': shadowConsent,
    'policyBlocked': policyBlocked,
    if (policyReason != null) 'policyReason': policyReason,
  };
}

Map<String, Object?> _jsonObject(Map<Object?, Object?> value) => {
  for (final entry in value.entries) '${entry.key}': entry.value,
};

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
