import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/thread_format.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/features/threads/presentation/widgets/thread_composer.dart';
import 'package:umbra/features/threads/presentation/widgets/thread_disclosure.dart';
import 'package:umbra/features/threads/presentation/widgets/thread_message_list.dart';
import 'package:umbra/features/threads/presentation/widgets/thread_notices.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/thread_fakes.dart';
import 'support/thread_screen_harness.dart';

/// Screen 8's chat composition: a compact disclosure, a grouped timeline with
/// day and clock markers, and a composer pinned above the keyboard.
void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides({FakeThreadApi? api, bool online = true}) => [
    threadApiProvider.overrideWithValue(api ?? FakeThreadApi()),
    threadCacheProvider.overrideWithValue(FakeThreadCache()),
    threadNowProvider.overrideWithValue(threadTestNow),
    isOnlineProvider.overrideWithValue(online),
    sessionStateProvider.overrideWithValue(AsyncData(SignedIn(threadOwner()))),
    outboxStoreProvider.overrideWithValue(MemoryOutboxStore()),
  ];

  Future<void> pump(
    WidgetTester tester, {
    FakeThreadApi? api,
    Size size = const Size(393, 852),
    Brightness brightness = Brightness.light,
  }) async {
    setThreadViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(api: api).cast(),
        child: threadApp(
          const ThreadScreen(threadId: 'thread-1'),
          theme: threadTheme(brightness, size.width),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  testWidgets('the empty thread reads as a chat with the composer at the '
      'bottom', (tester) async {
    await pump(tester, api: FakeThreadApi(messages: []));

    final screen = tester.getSize(find.byType(ThreadScreen));
    final composer = tester.getRect(find.byType(ThreadComposer));
    expect(composer.bottom, greaterThanOrEqualTo(screen.height - 1));
    expect(composer.top, greaterThan(screen.height * 0.6));

    // The disclosure stays compact and the prompt owns the space above the
    // pinned composer instead of leaving the first view half blank.
    final disclosure = tester.getRect(find.byType(ThreadDisclosureBanner));
    expect(disclosure.height, lessThan(120));
    final prompt = tester.getRect(find.text(l10n.threadEmptyTitle));
    final list = tester.getRect(find.byType(ThreadMessageList));
    expect(prompt.center.dy, greaterThan(list.top));
    expect(prompt.center.dy, lessThan(list.bottom));
    expect(list.bottom, lessThanOrEqualTo(composer.top));
    expect(find.byType(TextField), findsOneWidget);
  });

  testWidgets('a paused thread keeps the composer pinned and writable', (
    tester,
  ) async {
    final api = FakeThreadApi(
      detail: threadDetail(status: 'paused'),
      messages: [threadItem()],
      approval: threadApproval(),
    );
    await pump(tester, api: api);

    final composer = tester.getRect(find.byType(ThreadComposer));
    expect(composer.top, greaterThan(852 * 0.5));
    // A pause holds shadow replies; both owners can still write (FEAT-004).
    final field = tester.widget<TextField>(find.byType(TextField));
    expect(field.enabled, isTrue);
    expect(find.text(l10n.threadPausedTitle), findsOneWidget);
    expect(find.text(l10n.threadApprovalTitle), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'Still here.');
    await tester.pump();
    await tester.tap(find.byTooltip(l10n.threadComposerSend));
    await tester.pumpAndSettle();
    expect(api.sendCalls, 1);
  });

  testWidgets('a read-only thread pins the composer notice at the bottom', (
    tester,
  ) async {
    await pump(
      tester,
      api: FakeThreadApi(
        friendships: threadFriendshipPage(shadowConsent: 'none'),
      ),
    );

    final composer = tester.getRect(find.byType(ThreadComposer));
    expect(composer.bottom, greaterThanOrEqualTo(852 - 1));
    expect(find.text(l10n.threadComposerReadOnly), findsOneWidget);
    expect(find.byType(TextField), findsNothing);
  });

  testWidgets(
    'the composer stays above the keyboard and the timeline shrinks',
    (tester) async {
      await pump(tester, api: FakeThreadApi(messages: [threadItem()]));

      tester.view.viewInsets = const FakeViewPadding(bottom: 300);
      addTearDown(tester.view.resetViewInsets);
      await tester.pumpAndSettle();

      final composer = tester.getRect(find.byType(ThreadComposer));
      final list = tester.getRect(find.byType(ThreadMessageList));
      expect(composer.bottom, lessThanOrEqualTo(852 - 300 + 1));
      expect(list.bottom, lessThanOrEqualTo(composer.top + 1));
      expect(find.byType(TextField), findsOneWidget);
    },
  );

  testWidgets('the timeline groups senders and marks days and clock times', (
    tester,
  ) async {
    final first = threadMessage(
      id: 'm1',
      createdAt: DateTime.utc(2026, 12, 4, 9),
    );
    final second = threadMessage(
      id: 'm2',
      createdAt: DateTime.utc(2026, 12, 4, 9, 3),
    );
    final third = threadMessage(
      id: 'm3',
      createdAt: DateTime.utc(2026, 12, 5, 10),
    );
    await pump(
      tester,
      api: FakeThreadApi(
        messages: [
          threadItem(message: first),
          threadItem(message: second),
          threadItem(message: third),
        ],
      ),
    );

    // Consecutive messages from one sender share a header; a new day opens a
    // new group and carries its own day marker.
    expect(find.text("Ravi Menon's shadow"), findsNWidgets(2));
    expect(find.text(formatMessageDay(l10n, first.createdAt)), findsOneWidget);
    expect(find.text(formatMessageDay(l10n, third.createdAt)), findsOneWidget);
    expect(find.text(formatMessageTime(l10n, first.createdAt)), findsOneWidget);
  });

  testWidgets('the approval card follows the timeline above the composer', (
    tester,
  ) async {
    await pump(
      tester,
      api: FakeThreadApi(messages: [threadItem()], approval: threadApproval()),
    );

    final list = tester.getRect(find.byType(ThreadMessageList));
    final approval = tester.getRect(find.byType(ThreadApprovalPrompt));
    final composer = tester.getRect(find.byType(ThreadComposer));
    expect(approval.top, greaterThanOrEqualTo(list.top));
    expect(approval.bottom, lessThanOrEqualTo(composer.top + 1));
    expect(approval.bottom, lessThanOrEqualTo(list.bottom + 1));
    expect(find.text(l10n.threadApprovalTitle), findsOneWidget);
    expect(find.text(l10n.threadDisclosureShadowTitle), findsOneWidget);
  });

  testWidgets('the thread keeps the composer pinned at tablet', (tester) async {
    await pump(
      tester,
      api: FakeThreadApi(messages: [threadItem()], approval: threadApproval()),
      size: const Size(834, 1194),
    );

    final composer = tester.getRect(find.byType(ThreadComposer));
    expect(composer.bottom, greaterThanOrEqualTo(1194 - 1));
    expect(tester.takeException(), isNull);
  });
}
