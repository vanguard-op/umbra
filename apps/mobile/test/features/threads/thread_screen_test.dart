import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/theme/umbra_theme.dart';
import 'package:umbra/core/api/api_client.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/config/app_config.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/storage/outbox_store.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/features/threads/data/thread_models.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../../core/support/fakes.dart';
import '../home/support/home_fakes.dart'
    hide threadEntity, threadItem, threadMessage;
import 'support/thread_fakes.dart';

Future<RecordingTelemetryClient> pumpThread(
  WidgetTester tester, {
  required FakeThreadApi api,
  FakeThreadCache? cache,
  MemoryOutboxStore? outbox,
  ConnectivityStatus status = ConnectivityStatus.online,
  RecordingTelemetryClient? telemetry,
  DateTime? now,
  Size size = const Size(390, 844),
  Brightness brightness = Brightness.light,
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);

  final recorder = telemetry ?? RecordingTelemetryClient();
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        sessionStateProvider.overrideWithValue(
          AsyncData(SignedIn(testUser(displayName: 'Dana Whitfield'))),
        ),
        connectivityStatusProvider.overrideWithValue(AsyncData(status)),
        threadApiProvider.overrideWithValue(api),
        threadCacheProvider.overrideWithValue(cache ?? FakeThreadCache()),
        outboxStoreProvider.overrideWithValue(outbox ?? MemoryOutboxStore()),
        threadNowProvider.overrideWithValue(now ?? threadTestNow),
        telemetryClientProvider.overrideWithValue(recorder),
      ],
      child: MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        theme: brightness == Brightness.dark
            ? UmbraTheme.dark(umbraDeviceClassForWidth(size.width))
            : UmbraTheme.light(umbraDeviceClassForWidth(size.width)),
        home: const ThreadScreen(threadId: 'thread-1'),
      ),
    ),
  );
  await tester.pumpAndSettle();
  return recorder;
}

List<String> eventNames(RecordingTelemetryClient telemetry) => [
  for (final event in telemetry.events) event.name,
];

class _RejectingReplayClient extends ApiClient {
  _RejectingReplayClient()
    : super(
        httpClient: http.Client(),
        config: const AppConfig(apiBaseUrl: 'https://api.test'),
        sessionStore: FakeSessionStore(),
      );

  @override
  Future<Object?> send({
    required String method,
    required String path,
    Object? body,
    Map<String, String>? query,
    String? idempotencyKey,
    bool authenticated = true,
    bool refreshOnUnauthorized = true,
  }) async {
    throw const ApiException(ValidationFailure());
  }
}

void main() {
  testWidgets('renders the friend, agent badge, disclosure, and history', (
    tester,
  ) async {
    final telemetry = await pumpThread(tester, api: FakeThreadApi());

    expect(find.text('Ravi Menon'), findsWidgets);
    expect(find.text('Agent'), findsWidgets);
    expect(
      find.textContaining('between Dana Whitfield\'s shadow'),
      findsOneWidget,
    );
    expect(find.text('Saturday at ten works for both of us.'), findsOneWidget);
    expect(find.text('For Ravi Menon'), findsOneWidget);

    final names = eventNames(telemetry);
    expect(names, contains('disclosure_rendered'));
    expect(names, contains('shadow_message_sent'));
    final disclosure = telemetry.events.firstWhere(
      (event) => event.name == 'disclosure_rendered',
    );
    expect(disclosure.properties, {'kind': 'shadow_shadow'});
  });

  testWidgets('shows the empty state inside the disclosure banner', (
    tester,
  ) async {
    await pumpThread(tester, api: FakeThreadApi(messages: []));

    expect(find.text('No messages yet'), findsOneWidget);
    expect(find.text('Two shadows are speaking'), findsOneWidget);
  });

  testWidgets('shows the loading skeleton in the final shape', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          sessionStateProvider.overrideWithValue(
            AsyncData(SignedIn(testUser())),
          ),
          connectivityStatusProvider.overrideWithValue(
            const AsyncData(ConnectivityStatus.online),
          ),
          threadApiProvider.overrideWithValue(FakeThreadApi()),
          threadCacheProvider.overrideWithValue(FakeThreadCache()),
          outboxStoreProvider.overrideWithValue(MemoryOutboxStore()),
        ],
        child: MaterialApp(
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          theme: UmbraTheme.light(UmbraDeviceClass.mobile),
          home: const ThreadScreen(threadId: 'thread-1'),
        ),
      ),
    );
    await tester.pump();

    expect(find.bySemanticsLabel('Loading this conversation'), findsOneWidget);
    await tester.pumpAndSettle();
  });

  testWidgets('renders the paused, held, and self-harm crisis states for the '
      'sender', (tester) async {
    final held = threadItem(
      message: threadMessage(
        id: 'message-held',
        body: 'I have been thinking about hurting myself.',
        senderShadowId: 'shadow-1',
        disclosureLabel: "Dana's shadow",
        status: 'held',
      ),
      hold: threadHold(),
    );
    final hidden = threadItem(
      message: threadMessage(
        id: 'message-hidden',
        body: 'This message belongs to the other side.',
        senderShadowId: 'shadow-2',
        status: 'held',
      ),
      hold: threadHold(id: 'hold-2', messageId: 'message-hidden'),
    );
    final telemetry = await pumpThread(
      tester,
      api: FakeThreadApi(
        detail: threadDetail(status: 'paused'),
        messages: [held, hidden],
      ),
    );

    expect(find.text('This thread is paused'), findsOneWidget);
    expect(find.text('This message is held for review'), findsOneWidget);
    expect(find.text('Self-harm risk'), findsOneWidget);
    expect(find.text('82%'), findsOneWidget);
    expect(
      find.text('The message describes self-harm intent.'),
      findsOneWidget,
    );
    expect(find.text('Contact support'), findsOneWidget);
    expect(find.text('If you or someone else is in danger'), findsOneWidget);
    expect(
      find.text(
        'In the US and Canada, call or text 988 for the Suicide & Crisis Lifeline.',
      ),
      findsOneWidget,
    );
    expect(find.text('This message belongs to the other side.'), findsNothing);

    final composer = tester.widget<TextField>(
      find.widgetWithText(TextField, 'Write as yourself'),
    );
    expect(composer.enabled, isFalse);

    final names = eventNames(telemetry);
    expect(names, contains('safety_flag_raised'));
    expect(names, contains('crisis_resource_shown'));
    final flag = telemetry.events.firstWhere(
      (event) => event.name == 'safety_flag_raised',
    );
    expect(flag.properties, {'category': 'self_harm', 'status': 'held'});
  });

  testWidgets('renders a blocked message with its category, severity, and '
      'reason', (tester) async {
    final blocked = threadItem(
      message: threadMessage(
        id: 'message-blocked',
        body: 'I know where he lives.',
        senderShadowId: 'shadow-1',
        disclosureLabel: "Dana's shadow",
        status: 'blocked',
      ),
      hold: threadHold(
        id: 'hold-blocked',
        messageId: 'message-blocked',
        category: 'violence',
        severity: 0.74,
        reason: 'The message describes violence toward another person.',
        status: 'blocked',
      ),
    );

    final telemetry = await pumpThread(
      tester,
      api: FakeThreadApi(messages: [blocked]),
    );

    expect(find.text('This message was blocked'), findsOneWidget);
    expect(find.text('Violence risk'), findsOneWidget);
    expect(find.text('74%'), findsOneWidget);
    expect(
      find.text('The message describes violence toward another person.'),
      findsOneWidget,
    );
    expect(find.text('Contact support'), findsOneWidget);
    final flag = telemetry.events.firstWhere(
      (event) => event.name == 'safety_flag_raised',
    );
    expect(flag.properties, {'category': 'harassment', 'status': 'blocked'});
  });

  testWidgets('approves a ready request and leaves the action exits disabled', (
    tester,
  ) async {
    final api = FakeThreadApi(approval: threadApproval());
    final telemetry = await pumpThread(tester, api: api);

    expect(find.text('A decision needs you'), findsOneWidget);
    expect(
      find.text('Book a table for two on Saturday at 7:00 PM.'),
      findsOneWidget,
    );
    expect(find.text(r'$12.50'), findsOneWidget);

    final detailExit = tester.widget<TextButton>(
      find.widgetWithText(TextButton, 'View action detail'),
    );
    final logExit = tester.widget<TextButton>(
      find.widgetWithText(TextButton, 'View action log'),
    );
    expect(detailExit.onPressed, isNull);
    expect(logExit.onPressed, isNull);

    await tester.ensureVisible(find.widgetWithText(FilledButton, 'Approve'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Approve'));
    await tester.pumpAndSettle();

    expect(api.decisionCalls, 1);
    expect(api.lastApprovalStatus, 'approved');
    expect(find.text('Approved. Your shadow can continue.'), findsOneWidget);
    expect(eventNames(telemetry), contains('action_approved'));
  });

  testWidgets('edits the plan and amount before approving and shows both '
      'versions', (tester) async {
    final api = FakeThreadApi(approval: threadApproval());
    await pumpThread(tester, api: api);

    await tester.ensureVisible(find.widgetWithText(FilledButton, 'Edit'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Edit'));
    await tester.pumpAndSettle();

    await tester.ensureVisible(find.widgetWithText(TextField, 'Plan and time'));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.widgetWithText(TextField, 'Plan and time'),
      'Book a table for four on Saturday at 8:00 PM.',
    );
    await tester.enterText(find.widgetWithText(TextField, 'Amount'), '18.00');
    await tester.ensureVisible(
      find.widgetWithText(FilledButton, 'Approve edited action'),
    );
    await tester.pumpAndSettle();
    await tester.tap(
      find.widgetWithText(FilledButton, 'Approve edited action'),
    );
    await tester.pumpAndSettle();

    expect(
      api.lastEdits?.description,
      'Book a table for four on Saturday at 8:00 PM.',
    );
    expect(api.lastEdits?.costCents, 1800);
    expect(find.text('Approved with your changes.'), findsOneWidget);
    expect(find.text('Approved plan'), findsOneWidget);
    expect(find.text('Proposed plan'), findsOneWidget);
    expect(find.text(r'$18.00'), findsWidgets);
    expect(find.text(r'$12.50'), findsWidgets);
  });

  testWidgets('refuses an edit that changes nothing', (tester) async {
    final api = FakeThreadApi(approval: threadApproval());
    await pumpThread(tester, api: api);

    await tester.ensureVisible(find.widgetWithText(FilledButton, 'Edit'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Edit'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(
      find.widgetWithText(FilledButton, 'Approve edited action'),
    );
    await tester.pumpAndSettle();
    await tester.tap(
      find.widgetWithText(FilledButton, 'Approve edited action'),
    );
    await tester.pumpAndSettle();

    expect(
      find.text('Change the plan or amount before approving.'),
      findsOneWidget,
    );
    expect(api.decisionCalls, 0);
  });

  testWidgets('explains an expired request and asks for a new plan', (
    tester,
  ) async {
    final api = FakeThreadApi(
      approval: threadApproval(
        expiresAt: threadTestNow.subtract(const Duration(hours: 1)),
      ),
    );
    await pumpThread(tester, api: api);

    expect(find.text('This request expired'), findsOneWidget);
    expect(find.widgetWithText(FilledButton, 'Approve'), findsNothing);

    await tester.ensureVisible(
      find.widgetWithText(OutlinedButton, 'Ask for a new plan'),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(OutlinedButton, 'Ask for a new plan'));
    await tester.pumpAndSettle();

    final composer = tester.widget<TextField>(
      find.widgetWithText(TextField, 'Write as yourself'),
    );
    expect(composer.controller?.text, 'Could you propose a new plan?');
  });

  testWidgets('submits a report and confirms it', (tester) async {
    final api = FakeThreadApi();
    final telemetry = await pumpThread(tester, api: api);

    await tester.tap(find.byTooltip('Thread options'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Report'));
    await tester.pumpAndSettle();

    await tester.enterText(
      find.widgetWithText(TextField, 'What happened?'),
      'The shadow claimed to be Ravi.',
    );
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Send report'));
    await tester.pumpAndSettle();

    expect(api.reportCalls, 1);
    expect(
      find.text('Report received. Trust and Safety will review it.'),
      findsOneWidget,
    );
    final submitted = telemetry.events.firstWhere(
      (event) => event.name == 'report_submitted',
    );
    expect(submitted.properties, {'category': 'harassment'});
  });

  testWidgets('withdraws consent and becomes read-only', (tester) async {
    final api = FakeThreadApi();
    final telemetry = await pumpThread(tester, api: api);

    await tester.tap(find.byTooltip('Thread options'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Withdraw consent'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Withdraw consent'));
    await tester.pumpAndSettle();

    expect(api.withdrawCalls, 1);
    expect(find.text('Shadow contact has ended'), findsOneWidget);
    expect(eventNames(telemetry), contains('consent_withdrawn'));

    final composer = tester.widget<TextField>(
      find.widgetWithText(TextField, 'Write as yourself'),
    );
    expect(composer.enabled, isFalse);
  });

  testWidgets('takes over the conversation and announces it', (tester) async {
    final api = FakeThreadApi();
    final telemetry = await pumpThread(tester, api: api);

    await tester.tap(find.byTooltip('Thread options'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Take over'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, 'Take over'));
    await tester.pumpAndSettle();

    expect(api.takeoverCalls, 1);
    expect(find.text('You are speaking for yourself'), findsOneWidget);
    expect(eventNames(telemetry), contains('takeover_started'));
  });

  testWidgets('pauses the thread and holds the composer', (tester) async {
    final api = FakeThreadApi();
    await pumpThread(tester, api: api);

    await tester.tap(find.byTooltip('Pause thread'));
    await tester.pumpAndSettle();

    expect(api.updateCalls, 1);
    expect(find.text('This thread is paused'), findsOneWidget);
    final composer = tester.widget<TextField>(
      find.widgetWithText(TextField, 'Write as yourself'),
    );
    expect(composer.enabled, isFalse);
  });

  testWidgets('sends an owner message optimistically and clears the draft', (
    tester,
  ) async {
    final api = FakeThreadApi();
    await pumpThread(tester, api: api);

    await tester.enterText(
      find.widgetWithText(TextField, 'Write as yourself'),
      'Dinner at 7?',
    );
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Send'));
    await tester.pumpAndSettle();

    expect(api.sendCalls, 1);
    expect(api.lastSentBody, 'Dinner at 7?');
    expect(find.text('Dinner at 7?'), findsOneWidget);
    final composer = tester.widget<TextField>(
      find.widgetWithText(TextField, 'Write as yourself'),
    );
    expect(composer.controller?.text, isEmpty);
  });

  testWidgets('queues a message while offline and shows the sync notice', (
    tester,
  ) async {
    final outbox = MemoryOutboxStore();
    final cache = FakeThreadCache(
      snapshot: ThreadSnapshot(
        detail: threadDetail(),
        messages: [threadItem()],
        friendship: threadFriendship(),
      ),
    );
    await pumpThread(
      tester,
      api: FakeThreadApi(),
      cache: cache,
      outbox: outbox,
      status: ConnectivityStatus.offline,
    );

    expect(find.text('You are offline'), findsOneWidget);
    expect(find.widgetWithText(FilledButton, 'Queue message'), findsOneWidget);

    await tester.enterText(
      find.widgetWithText(TextField, 'Write as yourself'),
      'Dinner at 7?',
    );
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Queue message'));
    await tester.pumpAndSettle();

    expect(outbox.entries, hasLength(1));
    expect(outbox.entries.first.path, '/v1/threads/thread-1/messages');
    expect(find.text('Dinner at 7?'), findsOneWidget);
    expect(
      find.text('Queued to send when you are back online.'),
      findsOneWidget,
    );
    expect(find.text('Queued'), findsOneWidget);
  });

  testWidgets(
    'reports a closed outcome once and shows the thread as read-only',
    (tester) async {
      final telemetry = await pumpThread(
        tester,
        api: FakeThreadApi(detail: threadDetail(status: 'closed')),
      );

      expect(
        eventNames(telemetry).where((name) => name == 'thread_resolved'),
        hasLength(1),
      );
      expect(find.text('This thread is read-only.'), findsOneWidget);
    },
  );

  testWidgets('surfaces a rejected replay on the screen that owns it', (
    tester,
  ) async {
    final outbox = MemoryOutboxStore()
      ..entries = [
        OutboxEntry(
          id: 'entry-1',
          method: 'POST',
          path: '/v1/threads/thread-1/messages',
          body: '{"body":"Dinner at 7?"}',
          idempotencyKey: 'key-1',
          createdAt: threadTestCreatedAt,
        ),
      ];
    final cache = FakeThreadCache(
      snapshot: ThreadSnapshot(
        detail: threadDetail(),
        messages: [threadItem()],
        friendship: threadFriendship(),
      ),
    );

    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          sessionStateProvider.overrideWithValue(
            AsyncData(SignedIn(testUser())),
          ),
          connectivityStatusProvider.overrideWithValue(
            const AsyncData(ConnectivityStatus.offline),
          ),
          threadApiProvider.overrideWithValue(FakeThreadApi()),
          threadCacheProvider.overrideWithValue(cache),
          outboxStoreProvider.overrideWithValue(outbox),
          apiClientProvider.overrideWithValue(_RejectingReplayClient()),
          threadNowProvider.overrideWithValue(threadTestNow),
          telemetryClientProvider.overrideWithValue(RecordingTelemetryClient()),
        ],
        child: MaterialApp(
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          theme: UmbraTheme.light(UmbraDeviceClass.mobile),
          home: const ThreadScreen(threadId: 'thread-1'),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Dinner at 7?'), findsOneWidget);

    final container = ProviderScope.containerOf(
      tester.element(find.byType(ThreadScreen)),
    );
    await container.read(outboxReplayProvider.notifier).replay();
    await tester.pumpAndSettle();

    expect(find.text('Dinner at 7?'), findsNothing);
    expect(find.text('Check the entry and try again.'), findsOneWidget);
  });

  testWidgets('shows the inline error with retry and a way back', (
    tester,
  ) async {
    await pumpThread(
      tester,
      api: FakeThreadApi(detailError: const NetworkFailure()),
    );

    expect(find.text('This conversation did not load'), findsOneWidget);
    expect(find.widgetWithText(FilledButton, 'Try again'), findsOneWidget);
    expect(find.text('Back to conversations'), findsOneWidget);
  });

  testWidgets('renders the approval state at the tablet class in dark mode', (
    tester,
  ) async {
    await pumpThread(
      tester,
      api: FakeThreadApi(approval: threadApproval()),
      size: const Size(834, 1112),
      brightness: Brightness.dark,
    );

    expect(tester.takeException(), isNull);
    expect(find.text('A decision needs you'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsWidgets);
  });

  testWidgets('shows the cached thread when offline', (tester) async {
    final cache = FakeThreadCache(
      snapshot: ThreadSnapshot(
        detail: threadDetail(),
        messages: [threadItem()],
        friendship: threadFriendship(),
      ),
    );
    await pumpThread(
      tester,
      api: FakeThreadApi(),
      cache: cache,
      status: ConnectivityStatus.offline,
    );

    expect(find.text('Saturday at ten works for both of us.'), findsOneWidget);
    expect(find.text('You are offline'), findsOneWidget);
    expect(find.text('Two shadows are speaking'), findsOneWidget);
  });
}
