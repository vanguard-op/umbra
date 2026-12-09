import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/home/data/digest_models.dart';
import 'package:umbra/features/home/data/home_models.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/home/presentation/digest_format.dart';
import 'package:umbra/features/home/presentation/home_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/home_fakes.dart';
import 'support/home_screen_harness.dart';

class _PendingHomeApi extends FakeHomeApi {
  final _threads = Completer<ThreadPage>();
  final _approvals = Completer<ApprovalPage>();

  @override
  Future<ThreadPage> listThreads({String? cursor, int limit = 100}) =>
      _threads.future;

  @override
  Future<ApprovalPage> listApprovals({
    String status = 'pending',
    int limit = 100,
  }) => _approvals.future;
}

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  List<Object> overrides({
    FakeHomeApi? api,
    FakeHomeCache? cache,
    bool online = true,
  }) {
    return [
      homeApiProvider.overrideWithValue(api ?? FakeHomeApi()),
      homeCacheProvider.overrideWithValue(cache ?? FakeHomeCache()),
      homeNowProvider.overrideWithValue(homeTestNow),
      isOnlineProvider.overrideWithValue(online),
      sessionStateProvider.overrideWithValue(AsyncData(SignedIn(homeOwner()))),
    ];
  }

  Future<void> pump(
    WidgetTester tester, {
    required List<Object> providers,
    ThemeData? theme,
    bool settle = true,
    double textScale = 1,
  }) async {
    setViewport(tester);
    await tester.pumpWidget(
      ProviderScope(
        overrides: providers.cast(),
        child: homeApp(
          const HomeScreen(),
          theme: theme ?? homeTheme(Brightness.light, 390),
          textScale: textScale,
        ),
      ),
    );
    if (settle) {
      await tester.pumpAndSettle();
    } else {
      await tester.pump();
    }
  }

  testWidgets('the decision card owns the first view', (tester) async {
    final approval = approvalItem('approval-1');
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          approvals: [approval],
          threads: [threadItem('thread-1', name: 'Ravi Menon')],
        ),
      ),
    );

    expect(find.text(l10n.homeDecisionLabel), findsOneWidget);
    expect(find.text(approval.action.description), findsOneWidget);
    expect(find.text(l10n.homeThreadsHeading), findsOneWidget);

    final decisionY = tester
        .getTopLeft(find.text(approval.action.description))
        .dy;
    final threadsY = tester.getTopLeft(find.text(l10n.homeThreadsHeading)).dy;
    expect(decisionY, lessThan(threadsY));
  });

  testWidgets('loading shows skeletons in the final shape', (tester) async {
    await pump(
      tester,
      providers: overrides(api: _PendingHomeApi()),
      settle: false,
    );

    expect(find.bySemanticsLabel(l10n.loadingLabel), findsOneWidget);
    expect(find.text(l10n.homeDecisionLabel), findsNothing);
  });

  testWidgets('empty home offers the one invite action', (tester) async {
    await pump(tester, providers: overrides());

    expect(find.text(l10n.homeEmptyHeadline), findsOneWidget);
    expect(find.text(l10n.homeInviteAction), findsOneWidget);
  });

  testWidgets('a failed approval section keeps threads usable', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          approvalsError: true,
          threads: [threadItem('thread-1', name: 'Ravi Menon')],
        ),
      ),
    );

    expect(find.text(l10n.homeApprovalsError), findsOneWidget);
    expect(find.text(l10n.homeThreadsHeading), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('offline shows the cached summary with a queued notice', (
    tester,
  ) async {
    final approval = approvalItem('approval-1');
    await pump(
      tester,
      providers: overrides(
        online: false,
        cache: FakeHomeCache(
          approvals: ApprovalPage(items: [approval], nextCursor: null),
          threads: ThreadPage(
            items: [threadItem('thread-1', name: 'Ravi Menon')],
            nextCursor: null,
          ),
        ),
      ),
    );

    expect(find.text(l10n.offlineNotice), findsOneWidget);
    expect(find.text(approval.action.description), findsOneWidget);
  });

  testWidgets('the screen composes at mobile and tablet in both themes', (
    tester,
  ) async {
    final approval = approvalItem('approval-1');
    for (final entry in <(double, Brightness)>[
      (390, Brightness.light),
      (390, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      setViewport(tester, size: Size(entry.$1, 1180));
      await tester.pumpWidget(
        ProviderScope(
          overrides: overrides(
            api: FakeHomeApi(
              approvals: [approval],
              threads: [threadItem('thread-1')],
            ),
          ).cast(),
          child: homeApp(
            const HomeScreen(),
            theme: homeTheme(entry.$2, entry.$1),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text(l10n.homeDecisionLabel), findsOneWidget);
    }
  });

  testWidgets('an approval that failed offline still reports its section', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(approvalsError: true, threadsError: true),
      ),
    );
    expect(find.text(l10n.homeApprovalsError), findsOneWidget);
    expect(find.text(l10n.homeThreadsError), findsOneWidget);
    expect(find.byType(ApiException), findsNothing);
  });

  testWidgets('an empty digest card names when the next one is due', (
    tester,
  ) async {
    await pump(tester, providers: overrides(api: FakeHomeApi(digestHour: 8)));

    expect(find.text(l10n.homeDigestHeading), findsOneWidget);
    expect(
      find.text(
        l10n.homeDigestNoDigest(
          digestNextDueLabel(
            l10n,
            const DigestPreference(digestHour: 8),
            'Etc/UTC',
            homeTestNow,
          ),
        ),
      ),
      findsOneWidget,
    );
    expect(find.text(l10n.homeDigestSettings), findsOneWidget);
  });

  testWidgets('a 404 preference renders the digest-off state', (tester) async {
    await pump(
      tester,
      providers: overrides(api: FakeHomeApi(digestNotFound: true)),
    );

    expect(find.text(l10n.homeDigestHeading), findsOneWidget);
    expect(find.text(l10n.homeDigestOff), findsOneWidget);
  });

  testWidgets('a failed digest section retries without hiding the rest', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          digestError: true,
          threads: [threadItem('thread-1', name: 'Ravi Menon')],
        ),
      ),
    );

    expect(find.text(l10n.digestErrorHeadline), findsOneWidget);
    expect(find.text(l10n.homeThreadsHeading), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('offline shows the cached digest', (tester) async {
    final digest = digestView(
      'digest-1',
      counts: const DigestCounts(
        resolvedThread: 1,
        executedAction: 2,
        pendingApproval: 3,
        unfinished: 0,
      ),
    );
    await pump(
      tester,
      providers: overrides(
        online: false,
        cache: FakeHomeCache(
          threads: ThreadPage(
            items: [threadItem('thread-1', name: 'Ravi Menon')],
            nextCursor: null,
          ),
          latestDigest: LatestDigestSnapshot(
            digest: digest,
            preference: const DigestPreference(digestHour: 7),
          ),
        ),
      ),
    );

    expect(find.text(l10n.offlineNotice), findsOneWidget);
    expect(find.text(l10n.homeDigestApprovalsLabel), findsOneWidget);
    expect(find.text('3'), findsOneWidget);
  });

  testWidgets('offline without a cached digest shows its error state', (
    tester,
  ) async {
    await pump(
      tester,
      providers: overrides(
        online: false,
        cache: FakeHomeCache(
          threads: ThreadPage(
            items: [threadItem('thread-1', name: 'Ravi Menon')],
            nextCursor: null,
          ),
        ),
      ),
    );

    expect(find.text(l10n.digestErrorHeadline), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets('home survives the largest text scale', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          approvals: [approvalItem('approval-1')],
          threads: [threadItem('thread-1')],
        ),
      ),
      textScale: 2,
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('the newest digest shows its counts beneath the decision card', (
    tester,
  ) async {
    final approval = approvalItem('approval-1');
    final digest = digestView(
      'digest-1',
      counts: const DigestCounts(
        resolvedThread: 1,
        executedAction: 2,
        pendingApproval: 3,
        unfinished: 0,
      ),
    );
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          approvals: [approval],
          threads: [threadItem('thread-1')],
          digests: [digest],
        ),
      ),
    );

    expect(find.text(l10n.homeDigestActionsLabel), findsOneWidget);
    expect(find.text(l10n.homeDigestResolvedLabel), findsOneWidget);
    expect(find.text(l10n.homeDigestApprovalsLabel), findsOneWidget);
    expect(find.text('2'), findsOneWidget);
    expect(find.text('1'), findsOneWidget);
    expect(find.text('3'), findsOneWidget);
    expect(find.text(l10n.digestOpenDigest), findsOneWidget);

    final decisionY = tester
        .getTopLeft(find.text(approval.action.description))
        .dy;
    final digestY = tester.getTopLeft(find.text(l10n.homeDigestHeading)).dy;
    expect(decisionY, lessThan(digestY));
  });

  testWidgets('a held digest names when the quiet window ends', (tester) async {
    final digest = digestView(
      'digest-1',
      state: 'held',
      counts: const DigestCounts(
        resolvedThread: 0,
        executedAction: 1,
        pendingApproval: 2,
        unfinished: 0,
      ),
    );
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(
          digests: [digest],
          quietStart: '21:00',
          quietEnd: '07:00',
        ),
      ),
    );

    expect(find.text(l10n.homeDigestHeld('07:00')), findsOneWidget);
    expect(find.text(l10n.homeDigestApprovalsLabel), findsOneWidget);
  });

  testWidgets('a failed digest opens the screen to retry', (tester) async {
    await pump(
      tester,
      providers: overrides(
        api: FakeHomeApi(digests: [digestView('digest-1', state: 'failed')]),
      ),
    );

    expect(find.text(l10n.homeDigestFailed), findsOneWidget);
    expect(find.text(l10n.homeDigestOpenRetry), findsOneWidget);
  });

  testWidgets('the digest card opens Screen 27', (tester) async {
    final router = GoRouter(
      initialLocation: '/home',
      routes: [
        GoRoute(path: '/home', builder: (context, state) => const HomeScreen()),
        GoRoute(
          path: '/digest',
          builder: (context, state) =>
              const Scaffold(body: Text('digest destination')),
        ),
      ],
    );
    setViewport(tester);
    await tester.pumpWidget(
      ProviderScope(
        overrides: overrides(api: FakeHomeApi(digests: [digestView('digest-1')]))
            .cast(),
        child: MaterialApp.router(
          routerConfig: router,
          theme: homeTheme(Brightness.light, 390),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.ensureVisible(find.text(l10n.digestOpenDigest));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.digestOpenDigest));
    await tester.pumpAndSettle();

    expect(find.text('digest destination'), findsOneWidget);
  });
}
