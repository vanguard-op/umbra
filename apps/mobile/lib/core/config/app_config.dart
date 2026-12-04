import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:freezed_annotation/freezed_annotation.dart';

part 'app_config.freezed.dart';
part 'app_config.g.dart';

/// Build-time configuration injected through `--dart-define`.
///
/// The API base URL, environment, and public telemetry key are compiled into
/// the bundle rather than written into `lib/`, and secrets never enter either.
@freezed
abstract class AppConfig with _$AppConfig {
  const factory AppConfig({
    @Default('production') String environment,
    @Default('') String apiBaseUrl,
    @Default('') String telemetryKey,
  }) = _AppConfig;

  factory AppConfig.fromJson(Map<String, Object?> json) =>
      _$AppConfigFromJson(json);

  /// Reads the JSON object passed as `UMBRA_CONFIG`, or the safe defaults when
  /// no build-time configuration is present.
  factory AppConfig.fromEnvironment() {
    const raw = String.fromEnvironment('UMBRA_CONFIG');
    if (raw.isEmpty) {
      return const AppConfig();
    }
    return AppConfig.fromJson(jsonDecode(raw) as Map<String, Object?>);
  }
}

/// The configuration for the running build.
final appConfigProvider = Provider<AppConfig>(
  (ref) => AppConfig.fromEnvironment(),
);
