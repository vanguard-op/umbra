import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import 'preferences.dart';

/// A value cached for an offline read, with the time it was stored so a screen
/// can label it stale (Screens 6, 7, 9, 15 Offline states).
class CachedValue {
  const CachedValue({required this.value, required this.storedAt});

  final Object? value;
  final DateTime storedAt;

  bool isStale(Duration maxAge) => DateTime.now().difference(storedAt) > maxAge;
}

/// The offline read cache used by feature repositories.
///
/// Screen-level cache keys stay with the feature that owns the screen; this
/// layer only persists and retrieves them.
abstract class JsonCacheStore {
  Future<CachedValue?> read(String key);

  Future<void> write(String key, Object? value);

  Future<void> remove(String key);

  Future<void> clear();
}

/// Preferences-backed implementation for the small JSON snapshots the Phase 1
/// screens cache. It never holds credentials or message bodies in plaintext
/// beyond the screen's declared cached content.
class SharedPreferencesJsonCacheStore implements JsonCacheStore {
  SharedPreferencesJsonCacheStore({SharedPreferencesAsync? preferences})
    : _preferences = preferences ?? trySharedPreferences();

  static const _prefix = 'umbra.cache.';

  final SharedPreferencesAsync? _preferences;
  final Map<String, String> _fallback = {};

  @override
  Future<CachedValue?> read(String key) async {
    final raw = await _readRaw('$_prefix$key');
    if (raw == null || raw.isEmpty) {
      return null;
    }
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! Map) {
        return null;
      }
      final storedAt = DateTime.tryParse(decoded['storedAt'] as String? ?? '');
      if (storedAt == null) {
        return null;
      }
      return CachedValue(value: decoded['value'], storedAt: storedAt);
    } on FormatException {
      await remove(key);
      return null;
    }
  }

  @override
  Future<void> write(String key, Object? value) async {
    final payload = jsonEncode({
      'storedAt': DateTime.now().toUtc().toIso8601String(),
      'value': value,
    });
    await _writeRaw('$_prefix$key', payload);
  }

  @override
  Future<void> remove(String key) => _removeRaw('$_prefix$key');

  @override
  Future<void> clear() async {
    if (_preferences == null) {
      _fallback.clear();
      return;
    }
    final keys = await _preferences.getKeys();
    for (final key in keys) {
      if (key.startsWith(_prefix)) {
        await _preferences.remove(key);
      }
    }
  }

  Future<String?> _readRaw(String key) async {
    final preferences = _preferences;
    return preferences == null ? _fallback[key] : preferences.getString(key);
  }

  Future<void> _writeRaw(String key, String value) async {
    final preferences = _preferences;
    if (preferences == null) {
      _fallback[key] = value;
    } else {
      await preferences.setString(key, value);
    }
  }

  Future<void> _removeRaw(String key) async {
    final preferences = _preferences;
    if (preferences == null) {
      _fallback.remove(key);
    } else {
      await preferences.remove(key);
    }
  }
}
