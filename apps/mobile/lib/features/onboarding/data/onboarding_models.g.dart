// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'onboarding_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

_AgeAttestation _$AgeAttestationFromJson(Map<String, dynamic> json) =>
    _AgeAttestation(
      attestationToken: json['attestationToken'] as String,
      expiresAt: DateTime.parse(json['expiresAt'] as String),
    );

Map<String, dynamic> _$AgeAttestationToJson(_AgeAttestation instance) =>
    <String, dynamic>{
      'attestationToken': instance.attestationToken,
      'expiresAt': instance.expiresAt.toIso8601String(),
    };

_AuthChallenge _$AuthChallengeFromJson(Map<String, dynamic> json) =>
    _AuthChallenge(
      challengeId: json['challengeId'] as String,
      publicKey: json['publicKey'] as Map<String, dynamic>,
      expiresAt: DateTime.parse(json['expiresAt'] as String),
    );

Map<String, dynamic> _$AuthChallengeToJson(_AuthChallenge instance) =>
    <String, dynamic>{
      'challengeId': instance.challengeId,
      'publicKey': instance.publicKey,
      'expiresAt': instance.expiresAt.toIso8601String(),
    };

_Shadow _$ShadowFromJson(Map<String, dynamic> json) => _Shadow(
  id: json['id'] as String,
  userId: json['userId'] as String,
  name: json['name'] as String,
  tone: json['tone'] as String,
  status: json['status'] as String,
  modelVersion: json['modelVersion'] as String,
  createdAt: DateTime.parse(json['createdAt'] as String),
);

Map<String, dynamic> _$ShadowToJson(_Shadow instance) => <String, dynamic>{
  'id': instance.id,
  'userId': instance.userId,
  'name': instance.name,
  'tone': instance.tone,
  'status': instance.status,
  'modelVersion': instance.modelVersion,
  'createdAt': instance.createdAt.toIso8601String(),
};

_ShadowPreview _$ShadowPreviewFromJson(Map<String, dynamic> json) =>
    _ShadowPreview(
      text: json['text'] as String,
      generated: json['generated'] as bool,
      modelVersion: json['modelVersion'] as String?,
    );

Map<String, dynamic> _$ShadowPreviewToJson(_ShadowPreview instance) =>
    <String, dynamic>{
      'text': instance.text,
      'generated': instance.generated,
      'modelVersion': instance.modelVersion,
    };
