import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences_platform_interface/in_memory_shared_preferences_async.dart';
import 'package:shared_preferences_platform_interface/shared_preferences_async_platform_interface.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';
import 'package:umbra/core/telemetry/telemetry_event.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/friends/presentation/friends_screen.dart';
import 'package:umbra/features/settings/presentation/widgets/settings_choice_pill.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/friends_fakes.dart';
import 'support/friends_test_harness.dart';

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

  Future<void> tapButton(WidgetTester tester, String label) async {
    final finder = find.widgetWithText(UmbraButton, label);
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  Future<void> pumpFriends(
    WidgetTester tester, {
    required FakeFriendsApi api,
    TelemetryClient? telemetry,
    bool online = true,
  }) async {
    final rig = FriendsTestRig(api: api, telemetry: telemetry, online: online);
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();
  }

  Future<void> openVoiceSheet(WidgetTester tester) async {
    await tester.tap(find.byIcon(Icons.more_vert).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.friendsVoiceMenu));
    await tester.pumpAndSettle();
  }

  testWidgets('a friendship override shows its badge on the friend row', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [friendshipItem('friendship-1', status: 'accepted')],
      voices: {
        'friendship-1': friendVoiceEntity('friendship-1', voice: friendVoice()),
      },
    );

    await pumpFriends(tester, api: api);

    expect(find.text(l10n.friendsVoiceBadge(l10n.toneWarm)), findsOneWidget);
  });

  testWidgets('a friend without an override carries no voice badge', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [friendshipItem('friendship-1', status: 'accepted')],
    );

    await pumpFriends(tester, api: api);

    expect(find.text(l10n.friendsVoiceBadge(l10n.toneWarm)), findsNothing);
  });

  testWidgets('the sheet inherits the shadow voice and saves an override', (
    tester,
  ) async {
    final telemetry = _RecordingTelemetry();
    final api = FakeFriendsApi(
      accepted: [friendshipItem('friendship-1', status: 'accepted')],
      shadowVoice: friendVoice(
        tone: 'plain',
        formality: 'neutral',
        replyLength: 'balanced',
        emojiUse: 'sparing',
      ),
    );

    await pumpFriends(tester, api: api, telemetry: telemetry);
    await openVoiceSheet(tester);

    expect(
      find.text(l10n.friendsVoiceInheritNote('Ravi Menon')),
      findsOneWidget,
    );
    expect(find.text(l10n.friendsVoiceUseDefault), findsNothing);

    await tapPill(tester, 'Warm');
    await tapPill(tester, 'Casual');
    await tapButton(tester, l10n.friendsVoiceSave);

    expect(api.voiceWriteCalls, 1);
    expect(api.lastSavedVoice?.toJson(), {
      'tone': 'warm',
      'formality': 'casual',
      'replyLength': 'balanced',
      'emojiUse': 'sparing',
    });
    expect(find.text(l10n.friendsVoiceSaved('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.friendsVoiceBadge(l10n.toneWarm)), findsOneWidget);
    final updates = telemetry.events
        .where((event) => event.name == TelemetryEvents.voiceUpdated)
        .toList();
    expect(updates, hasLength(1));
    expect(updates.single.properties, {'scope': 'friendship', 'tone': 'warm'});
  });

  testWidgets('Use my default removes the override and clears the badge', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [friendshipItem('friendship-1', status: 'accepted')],
      voices: {
        'friendship-1': friendVoiceEntity(
          'friendship-1',
          voice: friendVoice(tone: 'formal'),
        ),
      },
    );

    await pumpFriends(tester, api: api);
    expect(find.text(l10n.friendsVoiceBadge(l10n.toneFormal)), findsOneWidget);

    await openVoiceSheet(tester);
    expect(
      find.text(l10n.friendsVoiceOverrideNote('Ravi Menon')),
      findsOneWidget,
    );

    await tapButton(tester, l10n.friendsVoiceUseDefault);

    expect(api.voiceDeleteCalls, 1);
    expect(api.voices, isEmpty);
    expect(
      find.text(l10n.friendsVoiceDefaultSaved('Ravi Menon')),
      findsOneWidget,
    );
    expect(find.text(l10n.friendsVoiceBadge(l10n.toneFormal)), findsNothing);
  });

  testWidgets('a failed save keeps the sheet open with the choices', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [friendshipItem('friendship-1', status: 'accepted')],
      voiceWriteError: true,
    );

    await pumpFriends(tester, api: api);
    await openVoiceSheet(tester);
    await tapPill(tester, 'Warm');
    await tapButton(tester, l10n.friendsVoiceSave);

    expect(find.text(l10n.friendsVoiceError), findsOneWidget);
    expect(
      find.widgetWithText(UmbraButton, l10n.friendsVoiceSave),
      findsOneWidget,
    );
    expect(api.lastSavedVoice?.tone, 'warm');
  });

  testWidgets('an unavailable preview shows the written sample', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [friendshipItem('friendship-1', status: 'accepted')],
      voicePreviewError: true,
    );

    await pumpFriends(tester, api: api);
    await openVoiceSheet(tester);

    expect(find.textContaining('Saturday works for me.'), findsOneWidget);
    expect(find.text(l10n.settingsVoicePreviewStatic), findsOneWidget);
  });
}
