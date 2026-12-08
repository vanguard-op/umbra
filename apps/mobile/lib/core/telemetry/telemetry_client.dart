// ignore_for_file: prefer_initializing_formals

import 'dart:async';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:package_info_plus/package_info_plus.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';

import '../storage/preferences.dart';
import 'telemetry_event.dart';

/// The identity and device properties attached to every event
/// (`docs/Umbra/analytics.md` common properties).
class TelemetryIdentity {
  const TelemetryIdentity({
    required this.anonymousId,
    required this.sessionId,
    required this.platform,
    required this.appVersion,
    required this.locale,
  });

  final String anonymousId;
  final String sessionId;
  final String platform;
  final String appVersion;
  final String locale;
}

/// Loads and persists the install identifier and the current session id.
class TelemetryIdentityStore {
  TelemetryIdentityStore({SharedPreferencesAsync? preferences})
    : _preferences = preferences ?? trySharedPreferences();

  static const _anonymousKey = 'umbra.telemetry.anonymous_id';
  static const _uuid = Uuid();

  final SharedPreferencesAsync? _preferences;
  String? _fallbackAnonymousId;

  Future<TelemetryIdentity> load() async {
    var anonymousId = await _readAnonymousId();
    if (anonymousId == null || anonymousId.isEmpty) {
      anonymousId = _uuid.v4();
      await _writeAnonymousId(anonymousId);
    }

    String appVersion;
    try {
      final info = await PackageInfo.fromPlatform();
      appVersion = info.version;
    } catch (_) {
      appVersion = 'unknown';
    }

    return TelemetryIdentity(
      anonymousId: anonymousId,
      sessionId: _uuid.v4(),
      platform: _platformName(),
      appVersion: appVersion,
      locale: PlatformDispatcher.instance.locale.toLanguageTag(),
    );
  }

  Future<String?> _readAnonymousId() async {
    final preferences = _preferences;
    return preferences == null
        ? _fallbackAnonymousId
        : preferences.getString(_anonymousKey);
  }

  Future<void> _writeAnonymousId(String value) async {
    final preferences = _preferences;
    if (preferences == null) {
      _fallbackAnonymousId = value;
    } else {
      await preferences.setString(_anonymousKey, value);
    }
  }

  String _platformName() {
    if (kIsWeb) {
      return 'web';
    }
    return defaultTargetPlatform.name.toLowerCase();
  }
}

/// Transport for a completed event envelope. The default sink drops events so a
/// build without a telemetry endpoint never writes anywhere surprising.
abstract class TelemetrySink {
  Future<void> send(Map<String, Object?> payload);
}

class NoopTelemetrySink implements TelemetrySink {
  const NoopTelemetrySink();

  @override
  Future<void> send(Map<String, Object?> payload) async {}
}

/// Shared telemetry client: consent gating, the common envelope, redaction, and
/// error, crash, and performance signals (`docs/Umbra/analytics.md`).
class TelemetryClient {
  TelemetryClient({
    required TelemetryIdentityStore identityStore,
    TelemetrySink? sink,
  }) : _identityStore = identityStore,
       _sink = sink ?? const NoopTelemetrySink();

  static const _uuid = Uuid();
  static const _maxBuffered = 100;

  static const _redactedKeys = {
    'body',
    'message',
    'messagetext',
    'content',
    'email',
    'displayname',
    'name',
    'token',
    'accesstoken',
    'refreshtoken',
    'photourl',
    'memory',
  };

  final TelemetryIdentityStore _identityStore;
  final TelemetrySink _sink;
  final List<Map<String, Object?>> _buffer = [];

  TelemetryIdentity? _identity;
  String? _userId;
  bool _consentGranted = false;
  bool _initialized = false;

  Future<void> initialize() async {
    if (_initialized) {
      return;
    }
    _initialized = true;
    try {
      _identity = await _identityStore.load();
    } catch (_) {
      _identity = null;
    }
    _flush();
  }

  /// Privacy notice acceptance controls product events only; error and crash
  /// signals stay available so a broken screen can be found.
  void setConsent(bool granted) {
    _consentGranted = granted;
    if (granted) {
      _flush();
    } else {
      _buffer.clear();
    }
  }

  bool get consentGranted => _consentGranted;

  /// Associates subsequent events with the signed-in account.
  void identify(String? userId) {
    _userId = userId;
  }

  void track(
    String name, {
    Map<String, Object?> properties = const {},
    TelemetrySurface surface = TelemetrySurface.product,
  }) {
    if (!_consentGranted || surface != TelemetrySurface.product) {
      return;
    }
    // The shared taxonomy rejects a name it does not declare and a payload
    // whose sanitized keys drift from the schema core validates against.
    final cleaned = _sanitize(properties);
    if (!TelemetryEvents.acceptsPayload(name, cleaned)) {
      return;
    }
    _enqueue(name, cleaned);
  }

  void trackError(
    Object error,
    StackTrace stack, {
    String? route,
    String? correlationId,
  }) {
    _enqueue('client_error', {
      'route': ?route,
      'stack': stack.toString(),
      'correlation_id': ?correlationId,
    });
  }

  void trackCrash(
    Object error,
    StackTrace stack, {
    required String deviceClass,
  }) {
    _enqueue('client_crash', {
      'device_class': deviceClass,
      'os_version': Platform.operatingSystemVersion,
      'error_type': error.runtimeType.toString(),
      'stack': stack.toString(),
    });
  }

  void trackPerformance({
    required String screen,
    required int ttiMs,
    int? fps,
  }) {
    _enqueue('client_performance', {
      'screen': screen,
      'tti_ms': ttiMs,
      'fps': ?fps,
    });
  }

  void _enqueue(String name, Map<String, Object?> properties) {
    final cleaned = _sanitize(properties);
    if (_initialized && _identity != null && _buffer.isEmpty) {
      _send(name, cleaned);
      return;
    }
    if (_buffer.length >= _maxBuffered) {
      _buffer.removeAt(0);
    }
    _buffer.add({'_name': name, ...cleaned});
  }

  void _flush() {
    final identity = _identity;
    if (identity == null || _buffer.isEmpty) {
      return;
    }
    final pending = List<Map<String, Object?>>.from(_buffer);
    _buffer.clear();
    for (final entry in pending) {
      final name = entry['_name'] as String;
      final properties = Map<String, Object?>.from(entry)..remove('_name');
      _send(name, properties);
    }
  }

  void _send(String name, Map<String, Object?> properties) {
    final identity = _identity;
    if (identity == null) {
      return;
    }
    final payload = <String, Object?>{
      'event_id': _uuid.v4(),
      'event': name,
      'occurred_at': DateTime.now().toUtc().toIso8601String(),
      'user_id': _userId ?? identity.anonymousId,
      'anonymous_id': identity.anonymousId,
      'session_id': identity.sessionId,
      'platform': identity.platform,
      'app_version': identity.appVersion,
      'locale': identity.locale,
      'properties': properties,
    };
    unawaited(_sink.send(payload));
  }

  Map<String, Object?> _sanitize(Map<String, Object?> properties) {
    return {
      for (final entry in properties.entries)
        if (entry.value != null &&
            !_redactedKeys.contains(entry.key.toLowerCase()))
          entry.key: entry.value,
    };
  }
}
