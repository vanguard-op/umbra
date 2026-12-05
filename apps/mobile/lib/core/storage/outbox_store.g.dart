// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'outbox_store.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

_OutboxEntry _$OutboxEntryFromJson(Map<String, dynamic> json) => _OutboxEntry(
  id: json['id'] as String,
  method: json['method'] as String,
  path: json['path'] as String,
  body: json['body'] as String?,
  idempotencyKey: json['idempotencyKey'] as String,
  createdAt: DateTime.parse(json['createdAt'] as String),
  attempts: (json['attempts'] as num?)?.toInt() ?? 0,
);

Map<String, dynamic> _$OutboxEntryToJson(_OutboxEntry instance) =>
    <String, dynamic>{
      'id': instance.id,
      'method': instance.method,
      'path': instance.path,
      'body': instance.body,
      'idempotencyKey': instance.idempotencyKey,
      'createdAt': instance.createdAt.toIso8601String(),
      'attempts': instance.attempts,
    };
