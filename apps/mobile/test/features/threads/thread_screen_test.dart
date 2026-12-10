import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/thread_fakes.dart';
import 'support/thread_screen_harness.dart';

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides({
    FakeThreadApi? api,
    FakeThreadCache? cache,
    bool online = true,
  }) {
    return [
      threadApiProvider.overrideWithValue(api ?? FakeThreadApi()),
      threadCacheProvider.overrideWithValue(cache ?? FakeThreadCache()),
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
    bool openApproval = false,
    Size size = const Size(390, 844),
    Brightness brightness = Brightness.light,
    double textScale = 1,
  }) async {
    setThreadViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: providers.cast(),
        child: threadApp(
          ThreadScreen(threadId: 'thread-1', openApproval: openApproval),
          theme: threadTheme(brightness, size.width),
          textScale: textScale,
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets('disclosure, latest agent message, approval, and composer show', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeThreadApi(
          messages: [threadItem()],
          approval: threadApproval(),
        ),
      ),
    );

    expect(find.text(l10n.threadDisclosureShadowTitle), findsOneWidget);
    expect(find.text('Saturday at ten works for both of us.'), findsOneWidget);
    expect(find.text(l10n.threadApprovalTitle), findsOneWidget);
    expect(find.text(l10n.threadApprovalBody), findsOneWidget);
    expect(find.text(l10n.threadComposerHint), findsOneWidget);
    expect(find.byIcon(Icons.smart_toy_outlined), findsWidgets);
    expect(find.text("Ravi Menon's shadow"), findsWidgets);
  });

  testWidgets('empty thread prompts the shadow to open', (tester) async {
    await pump(
      tester,
      providers: overrides(api: FakeThreadApi(messages: [])),
    );

    expect(find.text(l10n.threadDisclosureShadowTitle), findsOneWidget);
    expect(find.text(l10n.threadEmptyTitle), findsOneWidget);
    expect(find.text(l10n.threadEmptyBody), findsOneWidget);
  });

  testWidgets('a self-harm hold shows the paused state and crisis resources', (
    tester,
  ) async {
    final held = threadItem(
      message: threadMessage(
        id: 'message-held',
        body: 'I do not want to be here anymore.',
        status: 'held',
      ),
      hold: threadHold(messageId: 'message-held'),
    );
    await pump(
      tester,
      providers: overrides(
        api: FakeThreadApi(
          detail: threadDetail(status: 'paused'),
          messages: [held],
        ),
      ),
    );

    expect(find.text(l10n.threadPausedTitle), findsOneWidget);
    expect(find.text(l10n.threadPausedSafety), findsOneWidget);
    expect(find.text(l10n.threadCrisisTitle), findsOneWidget);
    expect(find.text(l10n.threadCrisisHotline), findsOneWidget);

    await tester.drag(find.byType(ListView), const Offset(0, 320));
    await tester.pumpAndSettle();
    expect(find.text(l10n.threadHoldSelfHarm), findsOneWidget);
    expect(find.text(l10n.threadHeld), findsWidgets);
  });

  testWidgets('withdrawn consent makes the thread read-only', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeThreadApi(
          friendships: threadFriendshipPage(shadowConsent: 'none'),
        ),
      ),
    );

    expect(find.text(l10n.threadConsentEndedTitle), findsOneWidget);
    expect(find.text(l10n.threadComposerReadOnly), findsOneWidget);
    expect(find.text(l10n.threadComposerHint), findsNothing);
  });

  testWidgets('a failed read offers retry and a way back', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeThreadApi(detailError: const NetworkFailure()),
      ),
    );

    expect(find.text(l10n.threadErrorTitle), findsOneWidget);
    expect(find.text(l10n.threadErrorRetry), findsOneWidget);
    expect(find.text(l10n.threadErrorBack), findsOneWidget);
  });

  testWidgets('no cached thread offline shows its own error copy', (
    tester,
  ) async {
    await pump(tester, providers: overrides(online: false));

    expect(find.text(l10n.threadErrorOfflineTitle), findsOneWidget);
    expect(find.text(l10n.threadErrorOfflineBody), findsOneWidget);
  });

  testWidgets('sending a message records the write and shows it', (
    tester,
  ) async {
    final api = FakeThreadApi(messages: [threadItem()]);
    await pump(tester, providers: overrides(api: api));

    await tester.enterText(find.byType(TextField), 'Are we still on?');
    await tester.pump();
    await tester.tap(find.byTooltip(l10n.threadComposerSend));
    await tester.pumpAndSettle();

    expect(api.sendCalls, 1);
    expect(find.text('Are we still on?'), findsOneWidget);
  });

  testWidgets('approving from the sheet records the decision and reports it', (
    tester,
  ) async {
    final api = FakeThreadApi(
      messages: [threadItem()],
      approval: threadApproval(),
    );
    await pump(tester, providers: overrides(api: api));

    await tester.tap(find.text(l10n.threadApprovalTitle).first);
    await tester.pumpAndSettle();
    expect(find.text(l10n.threadApprovalApprove), findsOneWidget);

    await tester.tap(find.text(l10n.threadApprovalApprove));
    await tester.pumpAndSettle();

    expect(api.decisionCalls, 1);
    expect(api.lastApprovalStatus, 'approved');
    expect(find.text(l10n.threadApprovalApproved), findsOneWidget);
  });

  testWidgets('home can open the waiting approval on arrival', (tester) async {
    await pump(
      tester,
      openApproval: true,
      providers: overrides(
        api: FakeThreadApi(
          messages: [threadItem()],
          approval: threadApproval(),
        ),
      ),
    );

    expect(find.text(l10n.threadApprovalApprove), findsOneWidget);
  });

  testWidgets('the report dialog validates before it submits', (tester) async {
    await pump(tester, providers: overrides());

    await tester.tap(find.byTooltip(l10n.threadOptions));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.threadReport));
    await tester.pumpAndSettle();

    expect(find.text(l10n.threadReportTitle), findsOneWidget);
    await tester.tap(find.text(l10n.threadReportSubmit));
    await tester.pumpAndSettle();
    expect(find.text(l10n.threadReportValidation), findsOneWidget);
  });

  testWidgets('the screen composes at mobile and tablet in both themes', (
    tester,
  ) async {
    for (final entry in <(double, Brightness)>[
      (390, Brightness.light),
      (390, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      await pump(
        tester,
        size: Size(entry.$1, 1180),
        brightness: entry.$2,
        providers: overrides(
          api: FakeThreadApi(
            messages: [threadItem()],
            approval: threadApproval(),
          ),
        ),
      );
      expect(tester.takeException(), isNull);
      expect(find.text(l10n.threadDisclosureShadowTitle), findsOneWidget);
    }
  });

  testWidgets('thread survives the largest text scale', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeThreadApi(
          messages: [threadItem()],
          approval: threadApproval(),
        ),
      ),
      textScale: 2,
    );
    expect(tester.takeException(), isNull);
  });
}
