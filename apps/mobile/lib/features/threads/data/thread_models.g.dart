// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'thread_models.dart';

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

_ThreadParticipantEntity _$ThreadParticipantEntityFromJson(
  Map<String, dynamic> json,
) => _ThreadParticipantEntity(
  id: json['id'] as String,
  threadId: json['threadId'] as String,
  userId: json['userId'] as String,
  role: json['role'] as String,
  joinedAt: DateTime.parse(json['joinedAt'] as String),
);

Map<String, dynamic> _$ThreadParticipantEntityToJson(
  _ThreadParticipantEntity instance,
) => <String, dynamic>{
  'id': instance.id,
  'threadId': instance.threadId,
  'userId': instance.userId,
  'role': instance.role,
  'joinedAt': instance.joinedAt.toIso8601String(),
};

_ThreadUserSummary _$ThreadUserSummaryFromJson(Map<String, dynamic> json) =>
    _ThreadUserSummary(
      id: json['id'] as String,
      displayName: json['displayName'] as String,
    );

Map<String, dynamic> _$ThreadUserSummaryToJson(_ThreadUserSummary instance) =>
    <String, dynamic>{'id': instance.id, 'displayName': instance.displayName};

_ThreadShadow _$ThreadShadowFromJson(Map<String, dynamic> json) =>
    _ThreadShadow(
      id: json['id'] as String,
      userId: json['userId'] as String,
      name: json['name'] as String,
      tone: json['tone'] as String,
      formality: json['formality'] as String? ?? 'neutral',
      replyLength: json['replyLength'] as String? ?? 'balanced',
      emojiUse: json['emojiUse'] as String? ?? 'sparing',
      status: json['status'] as String,
      modelVersion: json['modelVersion'] as String,
      createdAt: DateTime.parse(json['createdAt'] as String),
    );

Map<String, dynamic> _$ThreadShadowToJson(_ThreadShadow instance) =>
    <String, dynamic>{
      'id': instance.id,
      'userId': instance.userId,
      'name': instance.name,
      'tone': instance.tone,
      'formality': instance.formality,
      'replyLength': instance.replyLength,
      'emojiUse': instance.emojiUse,
      'status': instance.status,
      'modelVersion': instance.modelVersion,
      'createdAt': instance.createdAt.toIso8601String(),
    };

_ThreadProposalEntity _$ThreadProposalEntityFromJson(
  Map<String, dynamic> json,
) => _ThreadProposalEntity(
  id: json['id'] as String,
  ownerUserId: json['ownerUserId'] as String,
  friendshipId: json['friendshipId'] as String,
  recipientUserId: json['recipientUserId'] as String,
  draftBody: json['draftBody'] as String,
  status: json['status'] as String,
  threadId: json['threadId'] as String?,
  createdAt: DateTime.parse(json['createdAt'] as String),
  decidedAt: json['decidedAt'] == null
      ? null
      : DateTime.parse(json['decidedAt'] as String),
);

Map<String, dynamic> _$ThreadProposalEntityToJson(
  _ThreadProposalEntity instance,
) => <String, dynamic>{
  'id': instance.id,
  'ownerUserId': instance.ownerUserId,
  'friendshipId': instance.friendshipId,
  'recipientUserId': instance.recipientUserId,
  'draftBody': instance.draftBody,
  'status': instance.status,
  'threadId': instance.threadId,
  'createdAt': instance.createdAt.toIso8601String(),
  'decidedAt': instance.decidedAt?.toIso8601String(),
};

_ThreadProposalCardEntity _$ThreadProposalCardEntityFromJson(
  Map<String, dynamic> json,
) => _ThreadProposalCardEntity(
  proposal: ThreadProposalEntity.fromJson(
    json['proposal'] as Map<String, dynamic>,
  ),
  recipient: ThreadUserSummary.fromJson(
    json['recipient'] as Map<String, dynamic>,
  ),
  shadowConsent: json['shadowConsent'] as String,
  policyBlocked: json['policyBlocked'] as bool,
  policyReason: json['policyReason'] as String?,
  thread: json['thread'] == null
      ? null
      : ThreadEntity.fromJson(json['thread'] as Map<String, dynamic>),
);

Map<String, dynamic> _$ThreadProposalCardEntityToJson(
  _ThreadProposalCardEntity instance,
) => <String, dynamic>{
  'proposal': instance.proposal,
  'recipient': instance.recipient,
  'shadowConsent': instance.shadowConsent,
  'policyBlocked': instance.policyBlocked,
  'policyReason': instance.policyReason,
  'thread': instance.thread,
};

_ThreadProposalSendResult _$ThreadProposalSendResultFromJson(
  Map<String, dynamic> json,
) => _ThreadProposalSendResult(
  proposal: ThreadProposalEntity.fromJson(
    json['proposal'] as Map<String, dynamic>,
  ),
  thread: ThreadEntity.fromJson(json['thread'] as Map<String, dynamic>),
  message: ThreadMessageEntity.fromJson(
    json['message'] as Map<String, dynamic>,
  ),
);

Map<String, dynamic> _$ThreadProposalSendResultToJson(
  _ThreadProposalSendResult instance,
) => <String, dynamic>{
  'proposal': instance.proposal,
  'thread': instance.thread,
  'message': instance.message,
};

_ThreadDetailEntity _$ThreadDetailEntityFromJson(
  Map<String, dynamic> json,
) => _ThreadDetailEntity(
  thread: ThreadEntity.fromJson(json['thread'] as Map<String, dynamic>),
  participants: (json['participants'] as List<dynamic>)
      .map((e) => ThreadParticipantEntity.fromJson(e as Map<String, dynamic>))
      .toList(),
  users: (json['users'] as List<dynamic>)
      .map((e) => ThreadUserSummary.fromJson(e as Map<String, dynamic>))
      .toList(),
  shadows: (json['shadows'] as List<dynamic>)
      .map((e) => ThreadShadow.fromJson(e as Map<String, dynamic>))
      .toList(),
  proposals:
      (json['proposals'] as List<dynamic>?)
          ?.map(
            (e) => ThreadProposalCardEntity.fromJson(e as Map<String, dynamic>),
          )
          .toList() ??
      const <ThreadProposalCardEntity>[],
);

Map<String, dynamic> _$ThreadDetailEntityToJson(_ThreadDetailEntity instance) =>
    <String, dynamic>{
      'thread': instance.thread,
      'participants': instance.participants,
      'users': instance.users,
      'shadows': instance.shadows,
      'proposals': instance.proposals,
    };

_ThreadMessageEntity _$ThreadMessageEntityFromJson(Map<String, dynamic> json) =>
    _ThreadMessageEntity(
      id: json['id'] as String,
      threadId: json['threadId'] as String,
      senderType: json['senderType'] as String,
      senderUserId: json['senderUserId'] as String?,
      senderShadowId: json['senderShadowId'] as String?,
      body: json['body'] as String,
      disclosureLabel: json['disclosureLabel'] as String,
      status: json['status'] as String,
      memoryOutcome: json['memoryOutcome'] as String?,
      createdAt: DateTime.parse(json['createdAt'] as String),
    );

Map<String, dynamic> _$ThreadMessageEntityToJson(
  _ThreadMessageEntity instance,
) => <String, dynamic>{
  'id': instance.id,
  'threadId': instance.threadId,
  'senderType': instance.senderType,
  'senderUserId': instance.senderUserId,
  'senderShadowId': instance.senderShadowId,
  'body': instance.body,
  'disclosureLabel': instance.disclosureLabel,
  'status': instance.status,
  'memoryOutcome': instance.memoryOutcome,
  'createdAt': instance.createdAt.toIso8601String(),
};

_ThreadMessageHold _$ThreadMessageHoldFromJson(Map<String, dynamic> json) =>
    _ThreadMessageHold(
      id: json['id'] as String,
      messageId: json['messageId'] as String,
      category: json['category'] as String,
      severity: (json['severity'] as num?)?.toDouble(),
      reason: json['reason'] as String,
      status: json['status'] as String,
      reviewedAt: json['reviewedAt'] == null
          ? null
          : DateTime.parse(json['reviewedAt'] as String),
      createdAt: DateTime.parse(json['createdAt'] as String),
    );

Map<String, dynamic> _$ThreadMessageHoldToJson(_ThreadMessageHold instance) =>
    <String, dynamic>{
      'id': instance.id,
      'messageId': instance.messageId,
      'category': instance.category,
      'severity': instance.severity,
      'reason': instance.reason,
      'status': instance.status,
      'reviewedAt': instance.reviewedAt?.toIso8601String(),
      'createdAt': instance.createdAt.toIso8601String(),
    };

_ThreadMessageItem _$ThreadMessageItemFromJson(Map<String, dynamic> json) =>
    _ThreadMessageItem(
      message: ThreadMessageEntity.fromJson(
        json['message'] as Map<String, dynamic>,
      ),
      hold: json['hold'] == null
          ? null
          : ThreadMessageHold.fromJson(json['hold'] as Map<String, dynamic>),
    );

Map<String, dynamic> _$ThreadMessageItemToJson(_ThreadMessageItem instance) =>
    <String, dynamic>{'message': instance.message, 'hold': instance.hold};

_ThreadMessagePage _$ThreadMessagePageFromJson(Map<String, dynamic> json) =>
    _ThreadMessagePage(
      items: (json['items'] as List<dynamic>)
          .map((e) => ThreadMessageItem.fromJson(e as Map<String, dynamic>))
          .toList(),
      nextCursor: json['nextCursor'] as String?,
    );

Map<String, dynamic> _$ThreadMessagePageToJson(_ThreadMessagePage instance) =>
    <String, dynamic>{
      'items': instance.items,
      'nextCursor': instance.nextCursor,
    };

_ThreadApproval _$ThreadApprovalFromJson(Map<String, dynamic> json) =>
    _ThreadApproval(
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

Map<String, dynamic> _$ThreadApprovalToJson(_ThreadApproval instance) =>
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

_ThreadAction _$ThreadActionFromJson(Map<String, dynamic> json) =>
    _ThreadAction(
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

Map<String, dynamic> _$ThreadActionToJson(_ThreadAction instance) =>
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

_ThreadApprovalListItem _$ThreadApprovalListItemFromJson(
  Map<String, dynamic> json,
) => _ThreadApprovalListItem(
  approval: ThreadApproval.fromJson(json['approval'] as Map<String, dynamic>),
  action: ThreadAction.fromJson(json['action'] as Map<String, dynamic>),
);

Map<String, dynamic> _$ThreadApprovalListItemToJson(
  _ThreadApprovalListItem instance,
) => <String, dynamic>{
  'approval': instance.approval,
  'action': instance.action,
};

_ThreadApprovalPage _$ThreadApprovalPageFromJson(Map<String, dynamic> json) =>
    _ThreadApprovalPage(
      items: (json['items'] as List<dynamic>)
          .map(
            (e) => ThreadApprovalListItem.fromJson(e as Map<String, dynamic>),
          )
          .toList(),
      nextCursor: json['nextCursor'] as String?,
    );

Map<String, dynamic> _$ThreadApprovalPageToJson(_ThreadApprovalPage instance) =>
    <String, dynamic>{
      'items': instance.items,
      'nextCursor': instance.nextCursor,
    };

_ThreadApprovalDecision _$ThreadApprovalDecisionFromJson(
  Map<String, dynamic> json,
) => _ThreadApprovalDecision(
  approval: ThreadApproval.fromJson(json['approval'] as Map<String, dynamic>),
  action: ThreadAction.fromJson(json['action'] as Map<String, dynamic>),
  previousAction: json['previousAction'] == null
      ? null
      : ThreadAction.fromJson(json['previousAction'] as Map<String, dynamic>),
);

Map<String, dynamic> _$ThreadApprovalDecisionToJson(
  _ThreadApprovalDecision instance,
) => <String, dynamic>{
  'approval': instance.approval,
  'action': instance.action,
  'previousAction': instance.previousAction,
};

_ThreadFriendship _$ThreadFriendshipFromJson(Map<String, dynamic> json) =>
    _ThreadFriendship(
      id: json['id'] as String,
      requesterId: json['requesterId'] as String,
      addresseeId: json['addresseeId'] as String,
      status: json['status'] as String,
      shadowConsent: json['shadowConsent'] as String,
      createdAt: DateTime.parse(json['createdAt'] as String),
      respondedAt: json['respondedAt'] == null
          ? null
          : DateTime.parse(json['respondedAt'] as String),
    );

Map<String, dynamic> _$ThreadFriendshipToJson(_ThreadFriendship instance) =>
    <String, dynamic>{
      'id': instance.id,
      'requesterId': instance.requesterId,
      'addresseeId': instance.addresseeId,
      'status': instance.status,
      'shadowConsent': instance.shadowConsent,
      'createdAt': instance.createdAt.toIso8601String(),
      'respondedAt': instance.respondedAt?.toIso8601String(),
    };

_ThreadFriendshipItem _$ThreadFriendshipItemFromJson(
  Map<String, dynamic> json,
) => _ThreadFriendshipItem(
  friendship: ThreadFriendship.fromJson(
    json['friendship'] as Map<String, dynamic>,
  ),
  counterpart: ThreadUserSummary.fromJson(
    json['counterpart'] as Map<String, dynamic>,
  ),
);

Map<String, dynamic> _$ThreadFriendshipItemToJson(
  _ThreadFriendshipItem instance,
) => <String, dynamic>{
  'friendship': instance.friendship,
  'counterpart': instance.counterpart,
};

_ThreadFriendshipPage _$ThreadFriendshipPageFromJson(
  Map<String, dynamic> json,
) => _ThreadFriendshipPage(
  items: (json['items'] as List<dynamic>)
      .map((e) => ThreadFriendshipItem.fromJson(e as Map<String, dynamic>))
      .toList(),
  nextCursor: json['nextCursor'] as String?,
);

Map<String, dynamic> _$ThreadFriendshipPageToJson(
  _ThreadFriendshipPage instance,
) => <String, dynamic>{
  'items': instance.items,
  'nextCursor': instance.nextCursor,
};

_ThreadReportEntity _$ThreadReportEntityFromJson(Map<String, dynamic> json) =>
    _ThreadReportEntity(
      id: json['id'] as String,
      reporterUserId: json['reporterUserId'] as String?,
      reporterRef: json['reporterRef'] as String?,
      source: json['source'] as String,
      category: json['category'] as String,
      detail: json['detail'] as String,
      status: json['status'] as String,
      holdId: json['holdId'] as String?,
      threadId: json['threadId'] as String?,
      messageId: json['messageId'] as String?,
      createdAt: DateTime.parse(json['createdAt'] as String),
      resolvedAt: json['resolvedAt'] == null
          ? null
          : DateTime.parse(json['resolvedAt'] as String),
    );

Map<String, dynamic> _$ThreadReportEntityToJson(_ThreadReportEntity instance) =>
    <String, dynamic>{
      'id': instance.id,
      'reporterUserId': instance.reporterUserId,
      'reporterRef': instance.reporterRef,
      'source': instance.source,
      'category': instance.category,
      'detail': instance.detail,
      'status': instance.status,
      'holdId': instance.holdId,
      'threadId': instance.threadId,
      'messageId': instance.messageId,
      'createdAt': instance.createdAt.toIso8601String(),
      'resolvedAt': instance.resolvedAt?.toIso8601String(),
    };
