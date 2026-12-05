import 'dart:convert';

import 'package:freezed_annotation/freezed_annotation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'preferences.dart';

part 'outbox_store.freezed.dart';
part 'outbox_store.g.dart';

/// One queued owner write, persisted with the idempotency key C-001 requires
/// for message sends, approvals, action execution, and invite resolution.
@freezed
abstract class OutboxEntry with _$OutboxEntry {
  const factory OutboxEntry({
    required String id,
    required String method,
    required String path,
    String? body,
    required String idempotencyKey,
    required DateTime createdAt,
    @Default(0) int attempts,
  }) = _OutboxEntry;

  factory OutboxEntry.fromJson(Map<String, Object?> json) =>
      _$OutboxEntryFromJson(json);
}

/// Persists the pending write queue across launches.
abstract class OutboxStore {
  Future<List<OutboxEntry>> read();

  Future<void> write(List<OutboxEntry> entries);
}

/// Preferences-backed outbox; the queue is small and ordered.
class SharedPreferencesOutboxStore implements OutboxStore {
  SharedPreferencesOutboxStore({SharedPreferencesAsync? preferences})
    : _preferences = preferences ?? trySharedPreferences();

  static const _key = 'umbra.outbox.v1';

  final SharedPreferencesAsync? _preferences;
  String? _fallback;

  @override
  Future<List<OutboxEntry>> read() async {
    final raw = await _readRaw();
    if (raw == null || raw.isEmpty) {
      return const [];
    }
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! List) {
        return const [];
      }
      return decoded
          .whereType<Map>()
          .map(
            (item) => OutboxEntry.fromJson(
              item.map((key, value) => MapEntry(key.toString(), value)),
            ),
          )
          .toList(growable: false);
    } on FormatException {
      await _removeRaw();
      return const [];
    }
  }

  @override
  Future<void> write(List<OutboxEntry> entries) async {
    if (entries.isEmpty) {
      await _removeRaw();
      return;
    }
    final encoded = jsonEncode(entries.map((entry) => entry.toJson()).toList());
    final preferences = _preferences;
    if (preferences == null) {
      _fallback = encoded;
    } else {
      await preferences.setString(_key, encoded);
    }
  }

  Future<String?> _readRaw() async {
    final preferences = _preferences;
    return preferences == null ? _fallback : preferences.getString(_key);
  }

  Future<void> _removeRaw() async {
    final preferences = _preferences;
    if (preferences == null) {
      _fallback = null;
    } else {
      await preferences.remove(_key);
    }
  }
}
