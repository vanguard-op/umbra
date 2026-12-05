// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'policy_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

_PolicyRule _$PolicyRuleFromJson(Map<String, dynamic> json) => _PolicyRule(
  id: json['id'] as String,
  userId: json['userId'] as String,
  scopeType: json['scopeType'] as String,
  scopeId: json['scopeId'] as String?,
  actionCategory: json['actionCategory'] as String,
  decision: json['decision'] as String,
  spendLimitCents: (json['spendLimitCents'] as num?)?.toInt(),
  quietStart: json['quietStart'] as String?,
  quietEnd: json['quietEnd'] as String?,
  approvalWindowMinutes: (json['approvalWindowMinutes'] as num?)?.toInt(),
  createdAt: DateTime.parse(json['createdAt'] as String),
  updatedAt: DateTime.parse(json['updatedAt'] as String),
);

Map<String, dynamic> _$PolicyRuleToJson(_PolicyRule instance) =>
    <String, dynamic>{
      'id': instance.id,
      'userId': instance.userId,
      'scopeType': instance.scopeType,
      'scopeId': instance.scopeId,
      'actionCategory': instance.actionCategory,
      'decision': instance.decision,
      'spendLimitCents': instance.spendLimitCents,
      'quietStart': instance.quietStart,
      'quietEnd': instance.quietEnd,
      'approvalWindowMinutes': instance.approvalWindowMinutes,
      'createdAt': instance.createdAt.toIso8601String(),
      'updatedAt': instance.updatedAt.toIso8601String(),
    };

_PolicyRulePage _$PolicyRulePageFromJson(Map<String, dynamic> json) =>
    _PolicyRulePage(
      items: (json['items'] as List<dynamic>)
          .map((e) => PolicyRule.fromJson(e as Map<String, dynamic>))
          .toList(),
      nextCursor: json['nextCursor'] as String?,
    );

Map<String, dynamic> _$PolicyRulePageToJson(_PolicyRulePage instance) =>
    <String, dynamic>{
      'items': instance.items,
      'nextCursor': instance.nextCursor,
    };
