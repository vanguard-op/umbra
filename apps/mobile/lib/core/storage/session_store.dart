import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../api/api_models.dart';

/// Platform secure storage for the C-001 bearer and refresh tokens.
///
/// Tokens never enter preferences, logs, telemetry, or the widget tree
/// (NFR-019, mobile area rules). A cached [User] travels with them so the
/// signed-in shell can render cached content on an offline launch. The store is
/// a [ChangeNotifier] so the session controller learns when a request clears an
/// expired credential.
abstract class SessionStore extends ChangeNotifier {
  AuthTokens? get current;

  User? get cachedUser;

  /// Reads the persisted session once. Safe to call repeatedly.
  Future<void> ensureLoaded();

  Future<void> save(AuthTokens tokens, {User? user});

  Future<void> saveUser(User user);

  Future<void> clear();
}

/// Keychain (iOS) and Keystore-backed (Android) credential storage.
class SecureSessionStore extends SessionStore {
  SecureSessionStore({FlutterSecureStorage? storage})
    : _storage = storage ?? const FlutterSecureStorage();

  static const _key = 'umbra.session.v1';

  final FlutterSecureStorage _storage;
  AuthTokens? _current;
  User? _user;
  Future<void>? _loading;

  @override
  AuthTokens? get current => _current;

  @override
  User? get cachedUser => _user;

  @override
  Future<void> ensureLoaded() => _loading ??= _load();

  Future<void> _load() async {
    try {
      final raw = await _storage.read(key: _key);
      if (raw == null || raw.isEmpty) {
        return;
      }
      final decoded = jsonDecode(raw);
      if (decoded is! Map) {
        await clear();
        return;
      }
      final map = decoded.map((key, value) => MapEntry(key.toString(), value));
      final tokensJson = map['tokens'];
      final userJson = map['user'];
      if (tokensJson is Map) {
        _current = AuthTokens.fromJson(
          tokensJson.map((key, value) => MapEntry(key.toString(), value)),
        );
      }
      if (userJson is Map) {
        _user = User.fromJson(
          userJson.map((key, value) => MapEntry(key.toString(), value)),
        );
      }
    } on PlatformException {
      // A platform without a secure store (or a locked keychain) behaves as
      // signed out; the user signs in again rather than losing the app.
      _current = null;
      _user = null;
    } on MissingPluginException {
      _current = null;
      _user = null;
    } on FormatException {
      await clear();
    }
  }

  @override
  Future<void> save(AuthTokens tokens, {User? user}) async {
    _current = tokens;
    if (user != null) {
      _user = user;
    }
    notifyListeners();
    await _persist();
  }

  @override
  Future<void> saveUser(User user) async {
    _user = user;
    await _persist();
  }

  Future<void> _persist() async {
    final tokens = _current;
    if (tokens == null) {
      return;
    }
    final payload = jsonEncode({
      'tokens': tokens.toJson(),
      'user': _user?.toJson(),
    });
    try {
      await _storage.write(key: _key, value: payload);
    } on PlatformException {
      // Keep the in-memory session for this launch; the next launch asks the
      // user to sign in again.
    } on MissingPluginException {
      // Tests and unsupported platforms keep the in-memory session only.
    }
  }

  @override
  Future<void> clear() async {
    final hadSession = _current != null || _user != null;
    _current = null;
    _user = null;
    if (hadSession) {
      notifyListeners();
    }
    try {
      await _storage.delete(key: _key);
    } on PlatformException {
      // Nothing else to clear.
    } on MissingPluginException {
      // Nothing else to clear.
    }
  }
}
