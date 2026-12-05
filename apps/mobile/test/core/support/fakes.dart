// ignore_for_file: prefer_initializing_formals

import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/core/storage/session_store.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';

/// A session store with no platform channel, for controller and router tests.
class FakeSessionStore extends SessionStore {
  FakeSessionStore({AuthTokens? tokens, User? user})
    : _tokens = tokens,
      _user = user;

  AuthTokens? _tokens;
  User? _user;
  bool loaded = false;

  @override
  AuthTokens? get current => _tokens;

  @override
  User? get cachedUser => _user;

  @override
  Future<void> ensureLoaded() async {
    loaded = true;
  }

  @override
  Future<void> save(AuthTokens tokens, {User? user}) async {
    _tokens = tokens;
    if (user != null) {
      _user = user;
    }
    notifyListeners();
  }

  @override
  Future<void> saveUser(User user) async {
    _user = user;
  }

  @override
  Future<void> clear() async {
    _tokens = null;
    _user = null;
    notifyListeners();
  }
}

class RecordingTelemetrySink implements TelemetrySink {
  final List<Map<String, Object?>> payloads = [];

  @override
  Future<void> send(Map<String, Object?> payload) async {
    payloads.add(payload);
  }
}

User testUser({
  DateTime? ageAttestedAt,
  String status = 'active',
  String displayName = 'Ama Mensah',
  String timeZone = 'Etc/UTC',
}) {
  return User(
    id: 'user-1',
    displayName: displayName,
    email: 'ama@example.com',
    locale: 'en-US',
    timeZone: timeZone,
    role: 'user',
    ageAttestedAt: ageAttestedAt ?? DateTime.utc(2027, 1, 11, 9),
    status: status,
    createdAt: DateTime.utc(2027, 1, 10, 9),
  );
}

Map<String, Object?> testUserJson({
  DateTime? ageAttestedAt,
  String status = 'active',
  String timeZone = 'Etc/UTC',
}) {
  return {
    'id': 'user-1',
    'displayName': 'Ama Mensah',
    'email': 'ama@example.com',
    'locale': 'en-US',
    'timeZone': timeZone,
    'role': 'user',
    'ageAttestedAt': (ageAttestedAt ?? DateTime.utc(2027, 1, 11, 9))
        .toIso8601String(),
    'status': status,
    'createdAt': DateTime.utc(2027, 1, 10, 9).toIso8601String(),
  };
}

Map<String, Object?> testSessionJson({
  String accessToken = 'access-1',
  String refreshToken = 'refresh-1',
  int expiresIn = 1800,
}) {
  return {
    'accessToken': accessToken,
    'refreshToken': refreshToken,
    'tokenType': 'Bearer',
    'expiresIn': expiresIn,
    'user': testUserJson(),
  };
}
