import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/config/app_config.dart';

void main() {
  test('defaults to a production build with no endpoints', () {
    final config = AppConfig.fromJson(const {});

    expect(config.environment, 'production');
    expect(config.apiBaseUrl, isEmpty);
    expect(config.telemetryKey, isEmpty);
  });

  test('reads the values supplied by the build', () {
    final config = AppConfig.fromJson(const {
      'environment': 'staging',
      'apiBaseUrl': 'https://api.staging.umbra.app',
      'telemetryKey': 'public-key',
    });

    expect(config.environment, 'staging');
    expect(config.apiBaseUrl, 'https://api.staging.umbra.app');
    expect(config.telemetryKey, 'public-key');
    expect(config.toJson(), {
      'environment': 'staging',
      'apiBaseUrl': 'https://api.staging.umbra.app',
      'telemetryKey': 'public-key',
    });
  });
}
