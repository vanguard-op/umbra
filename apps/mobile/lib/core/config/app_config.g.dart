// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'app_config.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

_AppConfig _$AppConfigFromJson(Map<String, dynamic> json) => _AppConfig(
  environment: json['environment'] as String? ?? 'production',
  apiBaseUrl: json['apiBaseUrl'] as String? ?? '',
  telemetryKey: json['telemetryKey'] as String? ?? '',
);

Map<String, dynamic> _$AppConfigToJson(_AppConfig instance) =>
    <String, dynamic>{
      'environment': instance.environment,
      'apiBaseUrl': instance.apiBaseUrl,
      'telemetryKey': instance.telemetryKey,
    };
