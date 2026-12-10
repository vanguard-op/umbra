import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/memory/data/memory_providers.dart';
import 'package:umbra/features/threads/data/thread_models.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/thread_format.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../memory/support/memory_fakes.dart';
import 'support/thread_fakes.dart';
import 'support/thread_screen_harness.dart';

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  final ownerStatement = threadItem(
    message: threadMessage(
      id: 'message-owner',
      body: 'I prefer morning calls.',
      senderType: 'human',
      senderUserId: 'user-1',
      disclosureLabel: '',
      createdAt: threadTestCreatedAt,
    ),
  );
  final shadowReply = threadItem(
    message: threadMessage(
      id: 'message-reply',
      body: 'I will remember that.',
      senderType: 'shadow',
      senderShadowId: 'shadow-1',
      disclosureLabel: "Dana's shadow",
      memoryOutcome: 'proposed',
      createdAt: threadTestCreatedAt.add(const Duration(minutes: 1)),
    ),
  );

  List<Object> overrides({
    FakeThreadApi? api,
    FakeMemoryApi? memory,
    bool online = true,
  }) {
    return [
      threadApiProvider.overrideWithValue(api ?? FakeThreadApi()),
      memoryApiProvider.overrideWithValue(memory ?? FakeMemoryApi()),
      threadCacheProvider.overrideWithValue(FakeThreadCache()),
      threadNowProvider.overrideWithValue(threadTestNow),
      isOnlineProvider.overrideWithValue(online),
      sessionStateProvider.overrideWithValue(
        AsyncData(SignedIn(threadOwner())),
      ),
      outboxStoreProvider.overrideWithValue(MemoryOutboxStore()),
    ];
  }

  Future<void> pump(
    WidgetTester tester, {
    required List<Object> providers,
    Size size = const Size(390, 1100),
    Brightness brightness = Brightness.light,
    double textScale = 1,
  }) async {
    setThreadViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: providers.cast(),
        child: threadApp(
          const ThreadScreen(threadId: 'thread-1'),
          theme: threadTheme(brightness, size.width),
          textScale: textScale,
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  FakeThreadApi ownerShadowApi({
    List<ThreadMessageItem> messages = const [],
    bool autoReply = false,
  }) {
    return FakeThreadApi(
      detail: threadDetail(kind: 'owner_shadow'),
      messages: messages,
      autoReply: autoReply,
    );
  }

  testWidgets('the owner-shadow thread names the shadow and hides every '
      'moderation control', (tester) async {
    await pump(
      tester,
      providers: overrides(api: ownerShadowApi(messages: [shadowReply])),
    );

    expect(find.text(l10n.threadDisclosureOwnerTitle), findsOneWidget);
    expect(find.text(l10n.threadMemorySavedTitle), findsNothing);
    expect(find.text("Dana's shadow"), findsWidgets);
    expect(find.byTooltip(l10n.threadOptions), findsNothing);
    expect(find.text(l10n.threadReport), findsNothing);
    expect(find.text(l10n.threadWithdraw), findsNothing);
    expect(find.text(l10n.threadTakeOver), findsNothing);
    expect(find.text(l10n.threadIntentComposerHint), findsOneWidget);
  });

  testWidgets('the composer sends as the owner', (tester) async {
    final api = ownerShadowApi();
    await pump(tester, providers: overrides(api: api));

    await tester.enterText(
      find.byType(TextField).last,
      'I prefer morning calls.',
    );
    await tester.pump();
    await tester.tap(find.byTooltip(l10n.threadIntentComposerSend));
    await tester.pumpAndSettle();

    expect(api.sendCalls, 1);
    expect(api.lastSentBody, 'I prefer morning calls.');
  });

  testWidgets('a proposed memory follows the reply with its kind, statement, '
      'source time, and decisions', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, shadowReply]),
        memory: FakeMemoryApi(
          memories: [
            shadowMemory(
              'memory-1',
              content: 'Prefers morning calls.',
              sourceThreadId: 'thread-1',
              sourceMessageId: 'message-owner',
              status: 'proposed',
            ),
          ],
        ),
      ),
    );

    expect(find.text(l10n.threadMemoryProposalTitle), findsOneWidget);
    expect(find.text('Prefers morning calls.'), findsOneWidget);
    expect(find.text(l10n.memoryKindPreference), findsOneWidget);
    expect(
      find.text(
        l10n.threadMemoryProposalSource(
          formatMessageTime(l10n, threadTestCreatedAt),
        ),
      ),
      findsOneWidget,
    );
    expect(find.text(l10n.threadMemoryConfirm), findsOneWidget);
    expect(find.text(l10n.threadMemoryEdit), findsOneWidget);
    expect(find.text(l10n.threadMemoryDismiss), findsOneWidget);
    expect(find.text(l10n.threadMemoryNotSaved), findsNothing);
    expect(find.text(l10n.threadMemoryLimitedTitle), findsNothing);

    final replyY = tester.getTopLeft(find.text('I will remember that.')).dy;
    final cardY = tester
        .getTopLeft(find.text(l10n.threadMemoryProposalTitle))
        .dy;
    expect(cardY, greaterThan(replyY));
  });

  testWidgets('confirming makes the memory active and shows Remembered with '
      'the Shadow Memory link', (tester) async {
    final memory = FakeMemoryApi(
      memories: [
        shadowMemory(
          'memory-1',
          content: 'Prefers morning calls.',
          sourceThreadId: 'thread-1',
          sourceMessageId: 'message-owner',
          status: 'proposed',
        ),
      ],
    );
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, shadowReply]),
        memory: memory,
      ),
    );

    await tester.tap(find.text(l10n.threadMemoryConfirm));
    await tester.pumpAndSettle();

    expect(memory.lastUpdatedStatus, 'active');
    expect(find.text(l10n.threadMemorySavedTitle), findsOneWidget);
    expect(find.text('Prefers morning calls.'), findsOneWidget);
    expect(find.text(l10n.threadMemorySavedOpen), findsOneWidget);
    expect(find.text(l10n.threadMemoryConfirm), findsNothing);
  });

  testWidgets('the editor saves an edit and keeps the memory proposed', (
    tester,
  ) async {
    final memory = FakeMemoryApi(
      memories: [
        shadowMemory(
          'memory-1',
          content: 'Prefers morning calls.',
          sourceThreadId: 'thread-1',
          sourceMessageId: 'message-owner',
          status: 'proposed',
        ),
      ],
    );
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, shadowReply]),
        memory: memory,
      ),
    );

    await tester.tap(find.text(l10n.threadMemoryEdit));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadMemoryEditorTitle), findsOneWidget);
    expect(find.text(l10n.threadMemoryEditorNote), findsOneWidget);

    final field = find.descendant(
      of: find.byType(UmbraSheet),
      matching: find.byType(TextField),
    );
    await tester.enterText(field, 'Prefers calls before noon.');
    await tester.tap(find.widgetWithText(UmbraButton, l10n.memorySave));
    await tester.pumpAndSettle();

    expect(memory.lastUpdatedContent, 'Prefers calls before noon.');
    expect(memory.lastUpdatedStatus, isNull);
    expect(find.text('Prefers calls before noon.'), findsOneWidget);
    expect(find.text(l10n.threadMemoryConfirm), findsOneWidget);
  });

  testWidgets('the editor blocks a statement above 500 characters', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, shadowReply]),
        memory: FakeMemoryApi(
          memories: [
            shadowMemory(
              'memory-1',
              sourceThreadId: 'thread-1',
              sourceMessageId: 'message-owner',
              status: 'proposed',
            ),
          ],
        ),
      ),
    );

    await tester.tap(find.text(l10n.threadMemoryEdit));
    await tester.pumpAndSettle();

    final field = find.descendant(
      of: find.byType(UmbraSheet),
      matching: find.byType(TextField),
    );
    await tester.enterText(field, 'a' * 501);
    await tester.pump();

    expect(find.text(l10n.memoryCount(501)), findsOneWidget);
    expect(find.text(l10n.memoryLongError), findsOneWidget);
    expect(
      tester
          .widget<UmbraButton>(
            find.widgetWithText(UmbraButton, l10n.memorySave),
          )
          .onPressed,
      isNull,
    );
  });

  testWidgets('dismissing marks the memory deleted and removes the card', (
    tester,
  ) async {
    final memory = FakeMemoryApi(
      memories: [
        shadowMemory(
          'memory-1',
          content: 'Prefers morning calls.',
          sourceThreadId: 'thread-1',
          sourceMessageId: 'message-owner',
          status: 'proposed',
        ),
      ],
    );
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, shadowReply]),
        memory: memory,
      ),
    );

    await tester.tap(find.text(l10n.threadMemoryDismiss));
    await tester.pumpAndSettle();

    expect(memory.deletedIds, contains('memory-1'));
    expect(find.text(l10n.threadMemoryProposalTitle), findsNothing);
    expect(find.text('Prefers morning calls.'), findsNothing);
  });

  testWidgets('a failed confirm keeps the statement proposed and retries', (
    tester,
  ) async {
    final memory = FakeMemoryApi(
      memories: [
        shadowMemory(
          'memory-1',
          content: 'Prefers morning calls.',
          sourceThreadId: 'thread-1',
          sourceMessageId: 'message-owner',
          status: 'proposed',
        ),
      ],
      writeFailure: const NetworkFailure(),
    );
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, shadowReply]),
        memory: memory,
      ),
    );

    await tester.tap(find.text(l10n.threadMemoryConfirm));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadMemoryWriteError), findsOneWidget);
    expect(find.text('Prefers morning calls.'), findsOneWidget);

    memory.writeFailure = null;
    await tester.tap(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadMemorySavedTitle), findsOneWidget);
  });

  testWidgets('a reply with no memory shows the quiet not-saved note', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(autoReply: true),
        memory: FakeMemoryApi(),
      ),
    );

    await tester.enterText(find.byType(TextField).last, 'I like tea.');
    await tester.pump();
    await tester.tap(find.byTooltip(l10n.threadIntentComposerSend));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadMemoryNotSaved), findsOneWidget);
    expect(find.text(l10n.threadMemoryProposalTitle), findsNothing);
  });

  testWidgets('a reply reporting a limited memory shows only the limited '
      'notice', (tester) async {
    final limitedReply = threadItem(
      message: threadMessage(
        id: 'message-reply',
        body: 'I cannot reach your memories right now.',
        senderType: 'shadow',
        senderShadowId: 'shadow-1',
        disclosureLabel: "Dana's shadow",
        memoryOutcome: 'limited',
        createdAt: threadTestCreatedAt.add(const Duration(minutes: 1)),
      ),
    );
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, limitedReply]),
        // A failed memory read is not the outcome: the reply reports limited.
        memory: FakeMemoryApi(listFailure: const NetworkFailure()),
      ),
    );

    expect(find.text(l10n.threadMemoryLimitedTitle), findsOneWidget);
    expect(find.text(l10n.threadMemoryLimited), findsOneWidget);
    expect(find.text(l10n.threadMemoryNotSaved), findsNothing);
    expect(find.text(l10n.threadMemoryProposalTitle), findsNothing);
  });

  testWidgets('a reply reporting no outcome shows neither note even when a '
      'memory read fails', (tester) async {
    final noOutcomeReply = threadItem(
      message: threadMessage(
        id: 'message-reply',
        body: 'I will remember that.',
        senderType: 'shadow',
        senderShadowId: 'shadow-1',
        disclosureLabel: "Dana's shadow",
        createdAt: threadTestCreatedAt.add(const Duration(minutes: 1)),
      ),
    );
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, noOutcomeReply]),
        memory: FakeMemoryApi(listFailure: const NetworkFailure()),
      ),
    );

    expect(find.text(l10n.threadMemoryNotSaved), findsNothing);
    expect(find.text(l10n.threadMemoryLimitedTitle), findsNothing);
    expect(find.text(l10n.threadMemoryProposalTitle), findsNothing);
  });

  testWidgets('a proposed memory behind a null outcome stays hidden', (
    tester,
  ) async {
    final noOutcomeReply = threadItem(
      message: threadMessage(
        id: 'message-reply',
        body: 'I will remember that.',
        senderType: 'shadow',
        senderShadowId: 'shadow-1',
        disclosureLabel: "Dana's shadow",
        createdAt: threadTestCreatedAt.add(const Duration(minutes: 1)),
      ),
    );
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, noOutcomeReply]),
        memory: FakeMemoryApi(
          memories: [
            shadowMemory(
              'memory-1',
              content: 'Prefers morning calls.',
              sourceThreadId: 'thread-1',
              sourceMessageId: 'message-owner',
              status: 'proposed',
            ),
          ],
        ),
      ),
    );

    expect(find.text(l10n.threadMemoryProposalTitle), findsNothing);
    expect(find.text(l10n.threadMemoryNotSaved), findsNothing);
    expect(find.text(l10n.threadMemoryLimitedTitle), findsNothing);
  });

  testWidgets('a reply reporting nothing extracted shows only the not-saved '
      'note', (tester) async {
    final nothingReply = threadItem(
      message: threadMessage(
        id: 'message-reply',
        body: 'I will keep that in mind.',
        senderType: 'shadow',
        senderShadowId: 'shadow-1',
        disclosureLabel: "Dana's shadow",
        memoryOutcome: 'nothing_extracted',
        createdAt: threadTestCreatedAt.add(const Duration(minutes: 1)),
      ),
    );
    await pump(
      tester,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, nothingReply]),
        // A stale proposed memory never overrides the reply's outcome.
        memory: FakeMemoryApi(
          memories: [
            shadowMemory(
              'memory-1',
              content: 'Prefers morning calls.',
              sourceThreadId: 'thread-1',
              sourceMessageId: 'message-owner',
              status: 'proposed',
            ),
          ],
        ),
      ),
    );

    expect(find.text(l10n.threadMemoryNotSaved), findsOneWidget);
    expect(find.text(l10n.threadMemoryLimitedTitle), findsNothing);
    expect(find.text(l10n.threadMemoryProposalTitle), findsNothing);
  });

  testWidgets('the proposal card survives the largest text scale', (
    tester,
  ) async {
    await pump(
      tester,
      size: const Size(390, 1600),
      textScale: 2,
      providers: overrides(
        api: ownerShadowApi(messages: [ownerStatement, shadowReply]),
        memory: FakeMemoryApi(
          memories: [
            shadowMemory(
              'memory-1',
              sourceThreadId: 'thread-1',
              sourceMessageId: 'message-owner',
              status: 'proposed',
            ),
          ],
        ),
      ),
    );
    expect(tester.takeException(), isNull);
    expect(find.text(l10n.threadMemoryProposalTitle), findsOneWidget);
  });

  testWidgets('the owner-shadow states compose at tablet in both themes', (
    tester,
  ) async {
    for (final brightness in [Brightness.light, Brightness.dark]) {
      await pump(
        tester,
        size: const Size(834, 1180),
        brightness: brightness,
        providers: overrides(
          api: ownerShadowApi(messages: [ownerStatement, shadowReply]),
          memory: FakeMemoryApi(
            memories: [
              shadowMemory(
                'memory-1',
                sourceThreadId: 'thread-1',
                sourceMessageId: 'message-owner',
                status: 'proposed',
              ),
            ],
          ),
        ),
      );
      expect(tester.takeException(), isNull);
      expect(find.text(l10n.threadMemoryProposalTitle), findsOneWidget);
    }
  });
}
