import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';
import 'package:umbra/core/telemetry/telemetry_event.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/memory/data/memory_providers.dart';
import 'package:umbra/features/threads/data/thread_models.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../memory/support/memory_fakes.dart';
import 'support/thread_fakes.dart';
import 'support/thread_screen_harness.dart';

/// Screen 8's orchestration controls in the owner-shadow conversation
/// (FEAT-004, Flow 12).
void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides(FakeThreadApi api) => [
    threadApiProvider.overrideWithValue(api),
    memoryApiProvider.overrideWithValue(FakeMemoryApi()),
    threadCacheProvider.overrideWithValue(FakeThreadCache()),
    threadNowProvider.overrideWithValue(threadTestNow),
    isOnlineProvider.overrideWithValue(true),
    sessionStateProvider.overrideWithValue(AsyncData(SignedIn(threadOwner()))),
    outboxStoreProvider.overrideWithValue(MemoryOutboxStore()),
  ];

  Future<void> pump(
    WidgetTester tester,
    FakeThreadApi api, {
    TelemetryClient? telemetry,
  }) async {
    setThreadViewport(tester, size: const Size(390, 1200));
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          ...overrides(api),
          if (telemetry != null)
            telemetryClientProvider.overrideWithValue(telemetry),
        ].cast(),
        child: threadApp(
          const ThreadScreen(threadId: 'thread-1', focusIntent: true),
          theme: threadTheme(Brightness.light, 390),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  FakeThreadApi ownerShadowApi({
    ThreadProposalCardEntity? card,
    ThreadApprovalListItem? approval,
    ThreadEntity? spawnedThread,
    ApiFailure? sendError,
    ApiFailure? cancelError,
    ApiFailure? updateError,
  }) {
    final proposal = card ?? threadProposalCard();
    return FakeThreadApi(
      detail: threadDetail(kind: 'owner_shadow', proposals: [proposal]),
      messages: [],
      approval: approval,
      sendProposalError: sendError,
      cancelProposalError: cancelError,
      updateProposalError: updateError,
    );
  }

  testWidgets('the proposed card names the friend, consent, and draft', (
    tester,
  ) async {
    await pump(tester, ownerShadowApi());

    expect(find.text(l10n.threadProposalTitle), findsOneWidget);
    expect(find.text(l10n.threadProposalWith('Jonas Reed')), findsOneWidget);
    expect(
      find.text('Jonas, are you free for dinner this week?'),
      findsOneWidget,
    );
    expect(find.text(l10n.consentBadgePersistent), findsOneWidget);
    expect(find.text(l10n.threadProposalSend), findsOneWidget);
    expect(find.text(l10n.threadProposalEdit), findsOneWidget);
    expect(find.text(l10n.threadProposalCancel), findsOneWidget);
  });

  testWidgets('consent none disables Send and keeps Edit and Cancel', (
    tester,
  ) async {
    await pump(
      tester,
      ownerShadowApi(card: threadProposalCard(shadowConsent: 'none')),
    );

    expect(find.text(l10n.threadProposalConsentNone), findsOneWidget);
    expect(find.text(l10n.consentBadgeNone), findsOneWidget);
    final send = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.threadProposalSend),
    );
    expect(send.onPressed, isNull);
    expect(find.text(l10n.threadProposalEdit), findsOneWidget);
    expect(find.text(l10n.threadProposalCancel), findsOneWidget);
  });

  testWidgets('a policy block offers Cancel only', (tester) async {
    await pump(
      tester,
      ownerShadowApi(
        card: threadProposalCard(
          policyBlocked: true,
          policyReason: 'Messaging is off for this group.',
        ),
      ),
    );

    expect(
      find.text(
        l10n.threadProposalPolicyBlocked('Messaging is off for this group.'),
      ),
      findsOneWidget,
    );
    expect(find.text(l10n.threadProposalSend), findsNothing);
    expect(find.text(l10n.threadProposalEdit), findsNothing);
    expect(find.text(l10n.threadProposalCancel), findsOneWidget);
  });

  testWidgets('sending opens a thread listed in the Threads sheet', (
    tester,
  ) async {
    final api = ownerShadowApi();
    await pump(tester, api);

    await tester.tap(find.text(l10n.threadProposalSend));
    await tester.pumpAndSettle();

    expect(api.sendProposalCalls, 1);
    expect(find.text(l10n.threadProposalTitle), findsNothing);
    // The Threads action is the only dispatch surface; no spawned card or
    // notice stacks in the chat.
    expect(find.byTooltip(l10n.threadsTitle), findsOneWidget);
    expect(find.text(l10n.threadSpawnedActive), findsNothing);

    await tester.tap(find.byTooltip(l10n.threadsTitle));
    await tester.pumpAndSettle();

    expect(
      find.descendant(
        of: find.byType(UmbraSheet),
        matching: find.text(l10n.threadsTitle),
      ),
      findsOneWidget,
    );
    expect(find.text('Jonas Reed'), findsOneWidget);
    expect(find.text(l10n.threadSpawnedActive), findsOneWidget);
  });

  testWidgets('a refused send keeps the proposal and shows the error', (
    tester,
  ) async {
    final api = ownerShadowApi(sendError: const ConflictFailure());
    await pump(tester, api);

    await tester.tap(find.text(l10n.threadProposalSend));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadProposalSendError), findsOneWidget);
    expect(find.text(l10n.threadProposalTitle), findsOneWidget);
    expect(find.text(l10n.threadProposalSend), findsOneWidget);
  });

  testWidgets('cancelling opens nothing and states that nothing was sent', (
    tester,
  ) async {
    final api = ownerShadowApi();
    await pump(tester, api);

    await tester.tap(find.text(l10n.threadProposalCancel));
    await tester.pumpAndSettle();

    expect(api.cancelProposalCalls, 1);
    expect(find.text(l10n.threadProposalNothingSent), findsOneWidget);
    expect(find.text(l10n.threadProposalTitle), findsNothing);
  });

  testWidgets('the editor saves an edited draft before Send', (tester) async {
    final api = ownerShadowApi();
    await pump(tester, api);

    await tester.tap(find.text(l10n.threadProposalEdit));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadProposalEditorTitle), findsOneWidget);
    final field = find.descendant(
      of: find.byType(UmbraSheet),
      matching: find.byType(TextField),
    );
    await tester.enterText(field, 'Dinner on Friday at the Blue Room?');
    await tester.tap(
      find.widgetWithText(UmbraButton, l10n.threadProposalEditorSave),
    );
    await tester.pumpAndSettle();

    expect(api.updateProposalCalls, 1);
    expect(api.lastProposalDraft, 'Dinner on Friday at the Blue Room?');
    expect(find.text('Dinner on Friday at the Blue Room?'), findsOneWidget);
  });

  testWidgets('the editor blocks a draft above 4,000 characters', (
    tester,
  ) async {
    await pump(tester, ownerShadowApi());

    await tester.tap(find.text(l10n.threadProposalEdit));
    await tester.pumpAndSettle();

    final field = find.descendant(
      of: find.byType(UmbraSheet),
      matching: find.byType(TextField),
    );
    await tester.enterText(field, 'a' * 4001);
    await tester.pump();

    expect(find.text(l10n.threadProposalEditorLong), findsOneWidget);
    expect(
      tester
          .widget<UmbraButton>(
            find.widgetWithText(UmbraButton, l10n.threadProposalEditorSave),
          )
          .onPressed,
      isNull,
    );
  });

  testWidgets('a confirmed proposal is listed in the Threads sheet', (
    tester,
  ) async {
    final thread = threadEntity(id: 'thread-spawned', status: 'paused');
    await pump(
      tester,
      ownerShadowApi(
        card: threadProposalCard(status: 'confirmed', thread: thread),
      ),
    );

    await tester.tap(find.byTooltip(l10n.threadsTitle));
    await tester.pumpAndSettle();

    expect(
      find.descendant(
        of: find.byType(UmbraSheet),
        matching: find.text(l10n.threadsTitle),
      ),
      findsOneWidget,
    );
    expect(find.text('Jonas Reed'), findsOneWidget);
    expect(find.text(l10n.threadSpawnedPaused), findsOneWidget);
    expect(
      find.text(l10n.threadSpawnedLastReply(l10n.timeHoursAgo(2))),
      findsOneWidget,
    );
  });

  testWidgets('a pending approval from a spawned thread surfaces its card', (
    tester,
  ) async {
    final thread = threadEntity(id: 'thread-spawned');
    await pump(
      tester,
      ownerShadowApi(
        card: threadProposalCard(status: 'confirmed', thread: thread),
        approval: threadApproval(threadId: 'thread-spawned'),
      ),
    );

    expect(find.text(l10n.threadSpawnedApprovalTitle), findsOneWidget);
    expect(find.text(l10n.threadSpawnedApprovalReview), findsOneWidget);
    expect(
      find.text('Book a table for two on Saturday at 7:00 PM.'),
      findsOneWidget,
    );
  });

  testWidgets('the intent composer takes focus on entry', (tester) async {
    await pump(
      tester,
      ownerShadowApi(card: threadProposalCard(status: 'cancelled')),
    );

    expect(find.text(l10n.threadIntentComposerLabel), findsOneWidget);
    expect(find.byTooltip(l10n.threadIntentComposerSend), findsOneWidget);
    final field = tester.widget<TextField>(find.byType(TextField).last);
    expect(field.autofocus, isTrue);
  });

  testWidgets('reports a spawned thread that moved (EVT-044)', (tester) async {
    final telemetry = _RecordingTelemetryClient();
    final moved = threadEntity(id: 'thread-spawned')
        .copyWith(lastMessageAt: threadTestNow.add(const Duration(minutes: 5)));
    await pump(
      tester,
      ownerShadowApi(
        card: threadProposalCard(status: 'confirmed', thread: moved),
      ),
      telemetry: telemetry,
    );

    expect(telemetry.events, contains(TelemetryEvents.threadOutcomeReturned));
  });

  testWidgets('does not report a spawned thread that has not moved', (
    tester,
  ) async {
    final telemetry = _RecordingTelemetryClient();
    final thread = threadEntity(id: 'thread-spawned');
    await pump(
      tester,
      ownerShadowApi(
        card: threadProposalCard(status: 'confirmed', thread: thread),
      ),
      telemetry: telemetry,
    );

    expect(
      telemetry.events,
      isNot(contains(TelemetryEvents.threadOutcomeReturned)),
    );
  });
}

class _RecordingTelemetryClient extends TelemetryClient {
  _RecordingTelemetryClient() : super(identityStore: TelemetryIdentityStore());

  final List<String> events = [];

  @override
  void track(
    String name, {
    Map<String, Object?> properties = const {},
    TelemetrySurface surface = TelemetrySurface.product,
  }) {
    events.add(name);
  }
}
