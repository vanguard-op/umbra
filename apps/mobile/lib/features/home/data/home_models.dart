import 'package:freezed_annotation/freezed_annotation.dart';

import '../../../core/api/api_client.dart';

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

/// The digest hour Home caches and paints (Screen 6 Digest card).
///
/// This is the `NotificationPreference` projection Home needs, not a digest
/// entity: the contract exposes only the hour, and a null hour is the saved
/// "digest is off" answer (C-001 `GET /v1/notification-preference`).
class HomeDigestPreference {
  const HomeDigestPreference({this.digestHour});

  final int? digestHour;

  factory HomeDigestPreference.fromJson(Map<String, Object?> json) {
    final raw = json['digestHour'];
    if (raw == null) {
      return const HomeDigestPreference();
    }
    if (raw is! num) {
      throw const FormatException('digestHour is not a number.');
    }
    final hour = raw.toInt();
    if (hour < 0 || hour > 23) {
      throw const FormatException('digestHour is outside 0-23.');
    }
    return HomeDigestPreference(digestHour: hour);
  }

  Map<String, Object?> toJson() => {'digestHour': digestHour};
}

/// A cursor page of actions (C-001 `ActionPage`, Screens 15 and 16).
///
/// Home reads today's page for the digest summary and the activity feature
/// reads the same shape for the log, so the page lives with the action model
/// both share rather than being redefined per screen.
class ActionPage {
  const ActionPage({required this.items, this.nextCursor});

  final List<ActionEntity> items;
  final String? nextCursor;

  factory ActionPage.fromJson(Map<String, Object?> json) {
    final items = json['items'];
    if (items is! List) {
      throw const FormatException('items is not a list.');
    }
    final nextCursor = json['nextCursor'];
    return ActionPage(
      items: [
        for (final item in items)
          if (item is Map)
            ActionEntity.fromJson(asObjectMap(item))
          else
            throw const FormatException('an action item is not an object.'),
      ],
      nextCursor: nextCursor is String ? nextCursor : null,
    );
  }

  Map<String, Object?> toJson() => {
    'items': [for (final action in items) action.toJson()],
    'nextCursor': nextCursor,
  };
}
