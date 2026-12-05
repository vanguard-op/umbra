import 'package:freezed_annotation/freezed_annotation.dart';

part 'onboarding_models.freezed.dart';
part 'onboarding_models.g.dart';

/// The single-use adult attestation C-001 returns (Screen 2, FEAT-001).
@freezed
abstract class AgeAttestation with _$AgeAttestation {
  const factory AgeAttestation({
    required String attestationToken,
    required DateTime expiresAt,
  }) = _AgeAttestation;

  factory AgeAttestation.fromJson(Map<String, Object?> json) =>
      _$AgeAttestationFromJson(json);
}

/// A WebAuthn creation or assertion challenge from C-001 (Screen 3).
@freezed
abstract class AuthChallenge with _$AuthChallenge {
  const factory AuthChallenge({
    required String challengeId,
    required Map<String, Object?> publicKey,
    required DateTime expiresAt,
  }) = _AuthChallenge;

  factory AuthChallenge.fromJson(Map<String, Object?> json) =>
      _$AuthChallengeFromJson(json);
}

/// The owner's Shadow projection from C-001 (Screen 5, FEAT-013).
@freezed
abstract class Shadow with _$Shadow {
  const factory Shadow({
    required String id,
    required String userId,
    required String name,
    required String tone,
    required String status,
    required String modelVersion,
    required DateTime createdAt,
  }) = _Shadow;

  factory Shadow.fromJson(Map<String, Object?> json) => _$ShadowFromJson(json);
}

/// One tone preview from `POST /v1/shadows/me/preview` (Screen 5, FEAT-013).
@freezed
abstract class ShadowPreview with _$ShadowPreview {
  const factory ShadowPreview({
    required String text,
    required bool generated,
    String? modelVersion,
  }) = _ShadowPreview;

  factory ShadowPreview.fromJson(Map<String, Object?> json) =>
      _$ShadowPreviewFromJson(json);
}
