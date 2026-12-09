import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences_platform_interface/in_memory_shared_preferences_async.dart';
import 'package:shared_preferences_platform_interface/shared_preferences_async_platform_interface.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';
import 'package:umbra/core/telemetry/telemetry_event.dart';

import '../support/fakes.dart';

void main() {
  setUp(() {
    SharedPreferencesAsyncPlatform.instance =
        InMemorySharedPreferencesAsync.empty();
  });

  Future<(TelemetryClient, RecordingTelemetrySink)> clientWithSink() async {
    final sink = RecordingTelemetrySink();
    final client = TelemetryClient(
      identityStore: TelemetryIdentityStore(),
      sink: sink,
    );
    await client.initialize();
    return (client, sink);
  }

  test('suppresses product events until privacy consent is granted', () async {
    final (client, sink) = await clientWithSink();

    client.track(TelemetryEvents.threadOpened, properties: {'kind': 'plan'});
    expect(sink.payloads, isEmpty);

    client.setConsent(true);
    client.track(TelemetryEvents.threadOpened, properties: {'kind': 'plan'});

    expect(sink.payloads, hasLength(1));
    final payload = sink.payloads.single;
    expect(payload['event'], TelemetryEvents.threadOpened);
    expect(payload['event_id'], isNotEmpty);
    expect(payload['occurred_at'], isNotEmpty);
    expect(payload['anonymous_id'], isNotEmpty);
    expect(payload['session_id'], isNotEmpty);
    expect(payload['platform'], isNotEmpty);
    expect(payload['app_version'], isNotEmpty);
    expect(payload['locale'], isNotEmpty);
    expect(payload['properties'], {'kind': 'plan'});
  });

  test('suppresses events from the age gate and the invite page', () async {
    final (client, sink) = await clientWithSink();
    client.setConsent(true);

    client.track(
      TelemetryEvents.ageAttested,
      surface: TelemetrySurface.ageGate,
    );
    client.track(TelemetryEvents.inviteSent, surface: TelemetrySurface.invite);

    expect(sink.payloads, isEmpty);
  });

  test('never includes message text, email, or names in a payload', () async {
    final (client, sink) = await clientWithSink();
    client.setConsent(true);

    client.track(
      TelemetryEvents.shadowMessageSent,
      properties: {
        'kind': 'plan',
        'body': 'Meet at seven?',
        'email': 'ama@example.com',
        'displayName': 'Ama',
        'message': 'Meet at seven?',
      },
    );

    final properties =
        sink.payloads.single['properties']! as Map<String, Object?>;
    expect(properties, {'kind': 'plan'});
  });

  test('error and crash signals are reported without consent', () async {
    final (client, sink) = await clientWithSink();

    client.trackError(
      StateError('boom'),
      StackTrace.current,
      route: '/threads',
      correlationId: 'corr-1',
    );
    client.trackCrash(
      StateError('crash'),
      StackTrace.current,
      deviceClass: 'tablet',
    );
    client.trackPerformance(screen: '/home', ttiMs: 180, fps: 60);

    expect(sink.payloads.map((payload) => payload['event']), [
      'client_error',
      'client_crash',
      'client_performance',
    ]);
    final error = sink.payloads.first['properties']! as Map<String, Object?>;
    expect(error['route'], '/threads');
    expect(error['correlation_id'], 'corr-1');
    final crash = sink.payloads[1]['properties']! as Map<String, Object?>;
    expect(crash['device_class'], 'tablet');
  });

  test('withdrawing consent stops subsequent product events', () async {
    final (client, sink) = await clientWithSink();
    client.setConsent(true);
    client.track(
      TelemetryEvents.threadOpened,
      properties: {'kind': 'owner_shadow'},
    );
    client.setConsent(false);
    client.track(
      TelemetryEvents.threadOpened,
      properties: {'kind': 'owner_shadow'},
    );

    expect(sink.payloads, hasLength(1));
  });

  test('carries EVT-033 through EVT-038 with their declared keys', () async {
    final (client, sink) = await clientWithSink();
    client.setConsent(true);

    const events = <String, Map<String, Object?>>{
      TelemetryEvents.dataCopyRequested: {},
      TelemetryEvents.accountDeletionRequested: {},
      TelemetryEvents.threadPaused: {'cause': 'owner'},
      TelemetryEvents.threadResumed: {'cause': 'safety'},
      TelemetryEvents.friendshipRevoked: {},
      TelemetryEvents.voiceUpdated: {'scope': 'friendship', 'tone': 'warm'},
    };

    events.forEach((name, properties) {
      client.track(name, properties: properties);
    });

    expect(sink.payloads.map((payload) => payload['event']), events.keys);
  });

  test('rejects a 033-038 payload whose keys drift from the catalog', () async {
    final (client, sink) = await clientWithSink();
    client.setConsent(true);

    client.track(
      TelemetryEvents.dataCopyRequested,
      properties: {'cause': 'owner'},
    );
    client.track(TelemetryEvents.threadPaused);
    client.track(
      TelemetryEvents.voiceUpdated,
      properties: {'scope': 'friendship'},
    );
    client.track(
      TelemetryEvents.friendshipRevoked,
      properties: {'cause': 'owner'},
    );

    expect(sink.payloads, isEmpty);
  });

  test('carries EVT-039 through EVT-044 with their declared keys', () async {
    final (client, sink) = await clientWithSink();
    client.setConsent(true);

    const events = <String, Map<String, Object?>>{
      TelemetryEvents.intentReceived: {},
      TelemetryEvents.threadProposalShown: {'status': 'proposed'},
      TelemetryEvents.threadProposalConfirmed: {'status': 'confirmed'},
      TelemetryEvents.threadProposalCancelled: {'status': 'cancelled'},
      TelemetryEvents.threadSpawned: {'kind': 'shadow_shadow'},
      TelemetryEvents.threadOutcomeReturned: {'status': 'active'},
    };

    events.forEach((name, properties) {
      client.track(name, properties: properties);
    });

    expect(sink.payloads.map((payload) => payload['event']), events.keys);
  });

  test('rejects a 039-044 payload whose keys drift from the catalog', () async {
    final (client, sink) = await clientWithSink();
    client.setConsent(true);

    client.track(
      TelemetryEvents.intentReceived,
      properties: {'status': 'proposed'},
    );
    client.track(TelemetryEvents.threadProposalShown);
    client.track(
      TelemetryEvents.threadProposalConfirmed,
      properties: {'status': 'confirmed', 'kind': 'shadow_shadow'},
    );
    client.track(
      TelemetryEvents.threadProposalCancelled,
      properties: {'kind': 'shadow_shadow'},
    );
    client.track(
      TelemetryEvents.threadSpawned,
      properties: {'status': 'active'},
    );
    client.track(
      TelemetryEvents.threadOutcomeReturned,
      properties: {'kind': 'owner_shadow'},
    );

    expect(sink.payloads, isEmpty);
  });
}
