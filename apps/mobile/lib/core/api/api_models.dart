import 'package:freezed_annotation/freezed_annotation.dart';

part 'api_models.freezed.dart';
part 'api_models.g.dart';

/// The signed-in owner's projection from `GET /v1/users/me` (C-001 UserView).
@freezed
abstract class User with _$User {
  const factory User({
    required String id,
    required String displayName,
    required String email,
    String? photoUrl,
    required String locale,
    @Default('Etc/UTC') String timeZone,
    required String role,
    DateTime? ageAttestedAt,
    required String status,
    required DateTime createdAt,
  }) = _User;

  factory User.fromJson(Map<String, Object?> json) => _$UserFromJson(json);
}

/// A bearer session issued by C-001 (passkey, email code, or refresh).
@freezed
abstract class Session with _$Session {
  const factory Session({
    required String accessToken,
    required String refreshToken,
    @Default('Bearer') String tokenType,
    required int expiresIn,
    required User user,
  }) = _Session;

  factory Session.fromJson(Map<String, Object?> json) =>
      _$SessionFromJson(json);
}

/// Tokens held in platform secure storage; [expiresAt] is derived on receipt so
/// the client can refresh before the 30-minute access token lapses (NFR-019).
class AuthTokens {
  const AuthTokens({
    required this.accessToken,
    required this.refreshToken,
    required this.expiresAt,
  });

  final String accessToken;
  final String refreshToken;
  final DateTime expiresAt;

  bool get isExpired => !DateTime.now().isBefore(expiresAt);

  bool get needsRefresh =>
      DateTime.now().isAfter(expiresAt.subtract(const Duration(minutes: 1)));

  Map<String, Object?> toJson() => {
    'accessToken': accessToken,
    'refreshToken': refreshToken,
    'expiresAt': expiresAt.toUtc().toIso8601String(),
  };

  static AuthTokens? fromJson(Map<String, Object?> json) {
    final accessToken = json['accessToken'];
    final refreshToken = json['refreshToken'];
    final expiresAt = json['expiresAt'];
    if (accessToken is! String ||
        refreshToken is! String ||
        expiresAt is! String) {
      return null;
    }
    final parsedExpiry = DateTime.tryParse(expiresAt);
    if (parsedExpiry == null) {
      return null;
    }
    return AuthTokens(
      accessToken: accessToken,
      refreshToken: refreshToken,
      expiresAt: parsedExpiry,
    );
  }

  static AuthTokens fromSession(Session session) => AuthTokens(
    accessToken: session.accessToken,
    refreshToken: session.refreshToken,
    expiresAt: DateTime.now().toUtc().add(Duration(seconds: session.expiresIn)),
  );
}
