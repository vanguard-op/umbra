import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/settings/data/voice_models.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/features/threads/presentation/widgets/thread_app_bar.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/thread_fakes.dart';
import 'support/thread_screen_harness.dart';

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides({FakeThreadApi? api, bool online = true}) {
    return [
      threadApiProvider.overrideWithValue(api ?? FakeThreadApi()),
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
    required FakeThreadApi api,
    Size size = const Size(390, 1100),
  }) async {
    setThreadViewport(tester, size: size);
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(api: api).cast(),
        child: threadApp(
          const ThreadScreen(threadId: 'thread-1'),
          theme: threadTheme(Brightness.light, size.width),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(ThreadAppBar.identityKey));
    await tester.pumpAndSettle();
  }

  testWidgets('the profile names the shadow voice when no override is set', (
    tester,
  ) async {
    final api = FakeThreadApi(detail: threadDetail());

    await pump(tester, api: api);

    expect(
      find.text(l10n.threadProfileYourVoiceWith('Ravi Menon')),
      findsOneWidget,
    );
    expect(
      find.textContaining(l10n.threadVoiceTitle(l10n.toneWarm)),
      findsOneWidget,
    );
    expect(
      find.textContaining(
        '${l10n.voiceFormalitySummaryNeutral} · '
        '${l10n.voiceLengthSummaryBalanced} · '
        '${l10n.voiceEmojiSummarySparing}',
      ),
      findsOneWidget,
    );
    // The controller may rebuild once while the outbox resolves; what matters
    // is that the profile read the friendship voice.
    expect(api.voiceReadCalls, greaterThanOrEqualTo(1));
  });

  testWidgets('a friend override names the preset and every adjustment', (
    tester,
  ) async {
    final api = FakeThreadApi(
      detail: threadDetail(),
      voiceOverride: const VoiceSettings(
        tone: 'formal',
        formality: 'casual',
        replyLength: 'brief',
        emojiUse: 'never',
      ),
    );

    await pump(tester, api: api);

    expect(
      find.textContaining(l10n.threadVoiceOverride(l10n.toneFormal)),
      findsOneWidget,
    );
    expect(
      find.textContaining(
        '${l10n.voiceFormalitySummaryCasual} · '
        '${l10n.voiceLengthSummaryBrief} · '
        '${l10n.voiceEmojiSummaryNever}',
      ),
      findsOneWidget,
    );
  });

  testWidgets('an owner-shadow conversation names its own voice only', (
    tester,
  ) async {
    final api = FakeThreadApi(
      detail: threadDetail(kind: 'owner_shadow'),
      voiceOverride: const VoiceSettings(
        tone: 'formal',
        formality: 'casual',
        replyLength: 'brief',
        emojiUse: 'never',
      ),
    );

    await pump(tester, api: api);

    expect(find.text(l10n.threadProfileYourVoice), findsOneWidget);
    expect(
      find.textContaining(l10n.threadVoiceTitle(l10n.toneWarm)),
      findsOneWidget,
    );
    expect(
      find.textContaining(l10n.threadVoiceOverride(l10n.toneFormal)),
      findsNothing,
    );
  });

  testWidgets('a failed voice read keeps the shadow voice', (tester) async {
    final api = FakeThreadApi(
      detail: threadDetail(),
      voiceError: const NetworkFailure(),
    );

    await pump(tester, api: api);

    expect(
      find.textContaining(l10n.threadVoiceTitle(l10n.toneWarm)),
      findsOneWidget,
    );
    expect(find.textContaining('set for this friend'), findsNothing);
  });
}
