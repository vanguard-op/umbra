import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences_platform_interface/in_memory_shared_preferences_async.dart';
import 'package:shared_preferences_platform_interface/shared_preferences_async_platform_interface.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';
import 'package:umbra/core/telemetry/telemetry_event.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/settings/data/voice_models.dart';
import 'package:umbra/features/settings/presentation/widgets/settings_choice_pill.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/screen_harness.dart';
import 'support/settings_fakes.dart';

/// Records product events synchronously so the test never depends on the
/// telemetry transport or its identity store.
class _RecordingTelemetry extends TelemetryClient {
  _RecordingTelemetry() : super(identityStore: TelemetryIdentityStore());

  final List<({String name, Map<String, Object?> properties})> events = [];

  @override
  void track(
    String name, {
    Map<String, Object?> properties = const {},
    TelemetrySurface surface = TelemetrySurface.product,
  }) {
    events.add((name: name, properties: properties));
  }
}

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  setUp(() {
    SharedPreferencesAsyncPlatform.instance =
        InMemorySharedPreferencesAsync.empty();
  });

  Finder pill(String label) => find.descendant(
    of: find.byType(SettingsChoicePill),
    matching: find.text(label),
  );

  Future<void> tapPill(WidgetTester tester, String label) async {
    final finder = pill(label);
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  Future<void> tapSave(WidgetTester tester) async {
    final finder = find.widgetWithText(UmbraButton, l10n.settingsVoiceSave);
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  testWidgets('shows the saved voice and a generated preview', (tester) async {
    final api = FakeSettingsApi(
      voice: settingsVoice(tone: 'warm', formality: 'casual'),
    );

    await pumpSettingsScreen(tester, api: api, size: const Size(390, 844));

    expect(find.text(l10n.settingsVoiceHeading), findsOneWidget);
    expect(find.text(l10n.settingsVoicePresetLabel), findsOneWidget);
    expect(find.text(l10n.settingsVoiceFormalityLabel), findsOneWidget);
    expect(find.text(l10n.settingsVoiceReplyLengthLabel), findsOneWidget);
    expect(find.text(l10n.settingsVoiceEmojiLabel), findsOneWidget);
    expect(api.voiceReadCalls, 1);
    expect(find.text('Generated sample reply.'), findsOneWidget);
    expect(find.text(l10n.settingsVoicePreviewStatic), findsNothing);
  });

  testWidgets('the preview follows every unsaved choice', (tester) async {
    final api = FakeSettingsApi(
      preview: const VoicePreview(text: '', generated: false),
    );

    await pumpSettingsScreen(tester, api: api, size: const Size(390, 844));

    // Plain, neutral, balanced, sparing.
    expect(find.textContaining('Saturday works for me.'), findsOneWidget);

    await tapPill(tester, 'Warm');
    expect(find.textContaining('Saturday sounds lovely.'), findsOneWidget);

    await tapPill(tester, 'Casual');
    expect(
      find.textContaining("I'll book the table for seven"),
      findsOneWidget,
    );

    // Brief keeps the opening sentence only.
    await tapPill(tester, 'Brief');
    expect(find.textContaining("I'll book the table for seven"), findsNothing);

    await tapPill(tester, 'Never');
    expect(find.textContaining(l10n.voiceSampleEmojiSparing), findsNothing);
    expect(find.text(l10n.settingsVoicePreviewStatic), findsOneWidget);
    expect(
      api.lastPreviewVoice,
      settingsVoice(
        tone: 'warm',
        formality: 'casual',
        replyLength: 'brief',
        emojiUse: 'never',
      ),
    );
  });

  testWidgets('a model-unavailable preview keeps the written sample', (
    tester,
  ) async {
    final api = FakeSettingsApi(previewFailure: const ServerFailure());

    await pumpSettingsScreen(tester, api: api, size: const Size(390, 844));

    expect(find.textContaining('Saturday works for me.'), findsOneWidget);
    expect(find.text(l10n.settingsVoicePreviewStatic), findsOneWidget);
  });

  testWidgets('saving the voice sends all four values and EVT-038', (
    tester,
  ) async {
    final telemetry = _RecordingTelemetry();
    final api = FakeSettingsApi(
      preview: const VoicePreview(text: '', generated: false),
    );
    final cache = FakeSettingsCache(consent: true);

    await pumpSettingsScreen(
      tester,
      api: api,
      cache: cache,
      telemetry: telemetry,
      size: const Size(390, 844),
    );

    await tapPill(tester, 'Warm');
    await tapPill(tester, 'Casual');
    await tapPill(tester, 'Brief');
    await tapPill(tester, 'Never');

    await tapSave(tester);

    expect(api.voiceWriteCalls, 1);
    expect(
      api.lastSavedVoice,
      settingsVoice(
        tone: 'warm',
        formality: 'casual',
        replyLength: 'brief',
        emojiUse: 'never',
      ),
    );
    expect(find.text(l10n.settingsVoiceSaved), findsOneWidget);
    expect(cache.voice?.tone, 'warm');
    final updates = telemetry.events
        .where((event) => event.name == TelemetryEvents.voiceUpdated)
        .toList();
    expect(updates, hasLength(1));
    expect(updates.single.properties, {'scope': 'shadow', 'tone': 'warm'});
  });

  testWidgets('a failed save keeps the choices and reports inline', (
    tester,
  ) async {
    final api = FakeSettingsApi(voiceWriteFailure: const ServerFailure());

    await pumpSettingsScreen(tester, api: api, size: const Size(390, 844));

    await tapPill(tester, 'Warm');
    await tapSave(tester);

    expect(find.text(l10n.settingsVoiceSaveError), findsOneWidget);
    expect(api.lastSavedVoice?.tone, 'warm');
    expect(find.text(l10n.settingsVoiceSaved), findsNothing);
  });

  testWidgets('a failed read retries without blanking the section', (
    tester,
  ) async {
    final api = FakeSettingsApi(voiceReadFailure: const NetworkFailure());

    await pumpSettingsScreen(tester, api: api, size: const Size(390, 844));
    expect(find.text(l10n.settingsVoiceLoadError), findsWidgets);

    api.voiceReadFailure = null;
    final retry = find.text(l10n.retryLabel).last;
    await tester.ensureVisible(retry);
    await tester.pumpAndSettle();
    await tester.tap(retry);
    await tester.pumpAndSettle();

    expect(find.text(l10n.settingsVoicePresetLabel), findsOneWidget);
    expect(find.text('Generated sample reply.'), findsOneWidget);
  });

  testWidgets('offline keeps the cached voice and disables saving', (
    tester,
  ) async {
    final cache = FakeSettingsCache(voice: settingsVoice(tone: 'formal'));

    await pumpSettingsScreen(
      tester,
      cache: cache,
      online: false,
      size: const Size(390, 844),
    );

    expect(find.text(l10n.settingsVoiceOffline), findsOneWidget);
    final save = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.settingsVoiceSave),
    );
    expect(save.onPressed, isNull);
  });
}
