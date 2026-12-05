// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'memory_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

_ShadowMemory _$ShadowMemoryFromJson(Map<String, dynamic> json) =>
    _ShadowMemory(
      id: json['id'] as String,
      shadowId: json['shadowId'] as String,
      kind: json['kind'] as String,
      content: json['content'] as String,
      sourceThreadId: json['sourceThreadId'] as String?,
      sourceMessageId: json['sourceMessageId'] as String?,
      confidence: (json['confidence'] as num).toDouble(),
      status: json['status'] as String,
      createdAt: DateTime.parse(json['createdAt'] as String),
      updatedAt: DateTime.parse(json['updatedAt'] as String),
    );

Map<String, dynamic> _$ShadowMemoryToJson(_ShadowMemory instance) =>
    <String, dynamic>{
      'id': instance.id,
      'shadowId': instance.shadowId,
      'kind': instance.kind,
      'content': instance.content,
      'sourceThreadId': instance.sourceThreadId,
      'sourceMessageId': instance.sourceMessageId,
      'confidence': instance.confidence,
      'status': instance.status,
      'createdAt': instance.createdAt.toIso8601String(),
      'updatedAt': instance.updatedAt.toIso8601String(),
    };

_ShadowMemoryPage _$ShadowMemoryPageFromJson(Map<String, dynamic> json) =>
    _ShadowMemoryPage(
      items: (json['items'] as List<dynamic>)
          .map((e) => ShadowMemory.fromJson(e as Map<String, dynamic>))
          .toList(),
      nextCursor: json['nextCursor'] as String?,
    );

Map<String, dynamic> _$ShadowMemoryPageToJson(_ShadowMemoryPage instance) =>
    <String, dynamic>{
      'items': instance.items,
      'nextCursor': instance.nextCursor,
    };
