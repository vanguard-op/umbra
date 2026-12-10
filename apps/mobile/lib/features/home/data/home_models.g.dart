// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'home_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

_ThreadEntity _$ThreadEntityFromJson(Map<String, dynamic> json) =>
    _ThreadEntity(
      id: json['id'] as String,
      kind: json['kind'] as String,
      status: json['status'] as String,
      pauseCauses:
          (json['pauseCauses'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          const <String>[],
      pausedByUserId: json['pausedByUserId'] as String?,
      pausedAt: json['pausedAt'] == null
          ? null
          : DateTime.parse(json['pausedAt'] as String),
      disclosureState: json['disclosureState'] as String,
      createdAt: DateTime.parse(json['createdAt'] as String),
      lastMessageAt: DateTime.parse(json['lastMessageAt'] as String),
    );

Map<String, dynamic> _$ThreadEntityToJson(_ThreadEntity instance) =>
    <String, dynamic>{
      'id': instance.id,
      'kind': instance.kind,
      'status': instance.status,
      'pauseCauses': instance.pauseCauses,
      'pausedByUserId': instance.pausedByUserId,
      'pausedAt': instance.pausedAt?.toIso8601String(),
      'disclosureState': instance.disclosureState,
      'createdAt': instance.createdAt.toIso8601String(),
      'lastMessageAt': instance.lastMessageAt.toIso8601String(),
    };

_UserSummary _$UserSummaryFromJson(Map<String, dynamic> json) => _UserSummary(
  id: json['id'] as String,
  displayName: json['displayName'] as String,
);

Map<String, dynamic> _$UserSummaryToJson(_UserSummary instance) =>
    <String, dynamic>{'id': instance.id, 'displayName': instance.displayName};

_ThreadMessage _$ThreadMessageFromJson(Map<String, dynamic> json) =>
    _ThreadMessage(
      id: json['id'] as String,
      threadId: json['threadId'] as String,
      senderType: json['senderType'] as String,
      senderUserId: json['senderUserId'] as String?,
      senderShadowId: json['senderShadowId'] as String?,
      body: json['body'] as String,
      disclosureLabel: json['disclosureLabel'] as String,
      status: json['status'] as String,
      createdAt: DateTime.parse(json['createdAt'] as String),
    );

Map<String, dynamic> _$ThreadMessageToJson(_ThreadMessage instance) =>
    <String, dynamic>{
      'id': instance.id,
      'threadId': instance.threadId,
      'senderType': instance.senderType,
      'senderUserId': instance.senderUserId,
      'senderShadowId': instance.senderShadowId,
      'body': instance.body,
      'disclosureLabel': instance.disclosureLabel,
      'status': instance.status,
      'createdAt': instance.createdAt.toIso8601String(),
    };

_ThreadLastMessage _$ThreadLastMessageFromJson(Map<String, dynamic> json) =>
    _ThreadLastMessage(
      message: ThreadMessage.fromJson(json['message'] as Map<String, dynamic>),
    );

Map<String, dynamic> _$ThreadLastMessageToJson(_ThreadLastMessage instance) =>
    <String, dynamic>{'message': instance.message};

_PendingDecision _$PendingDecisionFromJson(Map<String, dynamic> json) =>
    _PendingDecision(
      approvalId: json['approvalId'] as String,
      actionDescription: json['actionDescription'] as String,
      actionCategory: json['actionCategory'] as String,
      costCents: (json['costCents'] as num).toInt(),
      currency: json['currency'] as String?,
      expiresAt: DateTime.parse(json['expiresAt'] as String),
    );

Map<String, dynamic> _$PendingDecisionToJson(_PendingDecision instance) =>
    <String, dynamic>{
      'approvalId': instance.approvalId,
      'actionDescription': instance.actionDescription,
      'actionCategory': instance.actionCategory,
      'costCents': instance.costCents,
      'currency': instance.currency,
      'expiresAt': instance.expiresAt.toIso8601String(),
    };

_ThreadListItem _$ThreadListItemFromJson(Map<String, dynamic> json) {
  $checkKeys(json, requiredKeys: const ['pendingDecision']);
  return _ThreadListItem(
    thread: ThreadEntity.fromJson(json['thread'] as Map<String, dynamic>),
    counterpart: json['counterpart'] == null
        ? null
        : UserSummary.fromJson(json['counterpart'] as Map<String, dynamic>),
    lastMessage: json['lastMessage'] == null
        ? null
        : ThreadLastMessage.fromJson(
            json['lastMessage'] as Map<String, dynamic>,
          ),
    waitingForOwner: json['waitingForOwner'] as bool,
    pendingDecision: json['pendingDecision'] == null
        ? null
        : PendingDecision.fromJson(
            json['pendingDecision'] as Map<String, dynamic>,
          ),
    title: json['title'] as String?,
  );
}

Map<String, dynamic> _$ThreadListItemToJson(_ThreadListItem instance) =>
    <String, dynamic>{
      'thread': instance.thread,
      'counterpart': instance.counterpart,
      'lastMessage': instance.lastMessage,
      'waitingForOwner': instance.waitingForOwner,
      'pendingDecision': instance.pendingDecision,
      'title': instance.title,
    };

_ThreadPage _$ThreadPageFromJson(Map<String, dynamic> json) => _ThreadPage(
  items: (json['items'] as List<dynamic>)
      .map((e) => ThreadListItem.fromJson(e as Map<String, dynamic>))
      .toList(),
  nextCursor: json['nextCursor'] as String?,
);

Map<String, dynamic> _$ThreadPageToJson(_ThreadPage instance) =>
    <String, dynamic>{
      'items': instance.items,
      'nextCursor': instance.nextCursor,
    };

_ApprovalEntity _$ApprovalEntityFromJson(Map<String, dynamic> json) =>
    _ApprovalEntity(
      id: json['id'] as String,
      actionId: json['actionId'] as String,
      ownerUserId: json['ownerUserId'] as String,
      status: json['status'] as String,
      note: json['note'] as String?,
      createdAt: DateTime.parse(json['createdAt'] as String),
      expiresAt: DateTime.parse(json['expiresAt'] as String),
      decidedAt: json['decidedAt'] == null
          ? null
          : DateTime.parse(json['decidedAt'] as String),
    );

Map<String, dynamic> _$ApprovalEntityToJson(_ApprovalEntity instance) =>
    <String, dynamic>{
      'id': instance.id,
      'actionId': instance.actionId,
      'ownerUserId': instance.ownerUserId,
      'status': instance.status,
      'note': instance.note,
      'createdAt': instance.createdAt.toIso8601String(),
      'expiresAt': instance.expiresAt.toIso8601String(),
      'decidedAt': instance.decidedAt?.toIso8601String(),
    };

_ActionEntity _$ActionEntityFromJson(Map<String, dynamic> json) =>
    _ActionEntity(
      id: json['id'] as String,
      threadId: json['threadId'] as String,
      actorShadowId: json['actorShadowId'] as String,
      ownerUserId: json['ownerUserId'] as String,
      category: json['category'] as String,
      targetService: json['targetService'] as String,
      description: json['description'] as String,
      riskLevel: json['riskLevel'] as String,
      status: json['status'] as String,
      reversible: json['reversible'] as bool,
      costCents: (json['costCents'] as num).toInt(),
      externalReference: json['externalReference'] as String?,
      createdAt: DateTime.parse(json['createdAt'] as String),
      executedAt: json['executedAt'] == null
          ? null
          : DateTime.parse(json['executedAt'] as String),
    );

Map<String, dynamic> _$ActionEntityToJson(_ActionEntity instance) =>
    <String, dynamic>{
      'id': instance.id,
      'threadId': instance.threadId,
      'actorShadowId': instance.actorShadowId,
      'ownerUserId': instance.ownerUserId,
      'category': instance.category,
      'targetService': instance.targetService,
      'description': instance.description,
      'riskLevel': instance.riskLevel,
      'status': instance.status,
      'reversible': instance.reversible,
      'costCents': instance.costCents,
      'externalReference': instance.externalReference,
      'createdAt': instance.createdAt.toIso8601String(),
      'executedAt': instance.executedAt?.toIso8601String(),
    };

_ApprovalListItem _$ApprovalListItemFromJson(Map<String, dynamic> json) =>
    _ApprovalListItem(
      approval: ApprovalEntity.fromJson(
        json['approval'] as Map<String, dynamic>,
      ),
      action: ActionEntity.fromJson(json['action'] as Map<String, dynamic>),
    );

Map<String, dynamic> _$ApprovalListItemToJson(_ApprovalListItem instance) =>
    <String, dynamic>{'approval': instance.approval, 'action': instance.action};

_ApprovalPage _$ApprovalPageFromJson(Map<String, dynamic> json) =>
    _ApprovalPage(
      items: (json['items'] as List<dynamic>)
          .map((e) => ApprovalListItem.fromJson(e as Map<String, dynamic>))
          .toList(),
      nextCursor: json['nextCursor'] as String?,
    );

Map<String, dynamic> _$ApprovalPageToJson(_ApprovalPage instance) =>
    <String, dynamic>{
      'items': instance.items,
      'nextCursor': instance.nextCursor,
    };
