import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../api/api_failure.dart';
import '../session/session_providers.dart';
import 'telemetry_client.dart';

/// Reports unhandled client errors, crashes, and performance signals with the
/// fields `docs/Umbra/analytics.md` names. It never receives message text.
class ErrorReporter {
  ErrorReporter(this._telemetry);

  final TelemetryClient _telemetry;
  String _deviceClass = 'mobile';

  void setDeviceClass(String deviceClass) {
    _deviceClass = deviceClass;
  }

  void reportUnhandled(Object error, StackTrace stack, {String? route}) {
    _telemetry.trackError(
      error,
      stack,
      route: route,
      correlationId: error is ApiException ? error.failure.correlationId : null,
    );
  }

  void reportCrash(Object error, StackTrace stack) {
    _telemetry.trackCrash(error, stack, deviceClass: _deviceClass);
  }

  void reportPerformance({
    required String screen,
    required int ttiMs,
    int? fps,
  }) {
    _telemetry.trackPerformance(screen: screen, ttiMs: ttiMs, fps: fps);
  }
}

final telemetryIdentityStoreProvider = Provider<TelemetryIdentityStore>(
  (ref) => TelemetryIdentityStore(),
);

/// The shared client. A build wires a real [TelemetrySink] when a telemetry
/// endpoint is configured; otherwise events are built and dropped.
final telemetryClientProvider = Provider<TelemetryClient>((ref) {
  return TelemetryClient(
    identityStore: ref.watch(telemetryIdentityStoreProvider),
  );
});

final errorReporterProvider = Provider<ErrorReporter>(
  (ref) => ErrorReporter(ref.watch(telemetryClientProvider)),
);

/// Privacy-notice acceptance (analytics consent gating).
class TelemetryConsentController extends Notifier<bool> {
  @override
  bool build() => false;

  void accept() {
    state = true;
    ref.read(telemetryClientProvider).setConsent(true);
  }

  void withdraw() {
    state = false;
    ref.read(telemetryClientProvider).setConsent(false);
  }
}

final telemetryConsentProvider =
    NotifierProvider<TelemetryConsentController, bool>(
      TelemetryConsentController.new,
    );

/// The signed-in owner id, linked to subsequent events by the app bootstrap.
final telemetryUserProvider = Provider<String?>((ref) {
  return ref.watch(sessionStateProvider).value?.user?.id;
});
