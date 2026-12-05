import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/app.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/features/home/data/home_models.dart';
import 'package:umbra/features/home/data/home_providers.dart';

import '../../core/support/fakes.dart';
import '../home/support/home_fakes.dart';

final _now = DateTime.utc(2026, 12, 5, 12);

Future<void> pumpConversations(
  WidgetTester tester, {
  required FakeHomeApi api,
  FakeHomeCache? cache,
  ConnectivityStatus status = ConnectivityStatus.online,
  RecordingTelemetryClient? telemetry,
  Size size = const Size(390, 844),
}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);

  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        sessionStateProvider.overrideWithValue(
          AsyncData(SignedIn(testUser(displayName: 'Dana Whitfield'))),
        ),
        connectivityStatusProvider.overrideWithValue(AsyncData(status)),
        homeApiProvider.overrideWithValue(api),
        homeCacheProvider.overrideWithValue(cache ?? FakeHomeCache()),
        homeNowProvider.overrideWithValue(_now),
        if (telemetry != null)
          telemetryClientProvider.overrideWithValue(telemetry),
      ],
      child: const UmbraApp(),
    ),
  );
  await tester.pumpAndSettle();

  await tester.tap(find.text('Conversations'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('the waiting row comes first, truncates to two lines, and keeps '
      'its timestamp', (tester) async {
    const longBody =
        'The restaurant has two tables left and we still need to confirm the '
        'time before the deposit closes this evening.';
    await pumpConversations(
      tester,
      api: FakeHomeApi(
        threads: [
          threadItem(
            'thread-regular',
            name: 'Ravi Menon',
            body: 'Saturday at ten works.',
            lastMessageAt: DateTime.utc(2026, 12, 5, 11),
          ),
          threadItem(
            'thread-waiting',
            name: 'Mira Chen',
            waitingForOwner: true,
            body: longBody,
            lastMessageAt: DateTime.utc(2026, 12, 5, 10),
          ),
        ],
      ),
    );

    expect(
      tester.getTopLeft(find.text('Mira Chen')).dy,
      lessThan(tester.getTopLeft(find.text('Ravi Menon')).dy),
    );
    final preview = tester.widget<Text>(find.text(longBody));
    expect(preview.maxLines, 2);
    expect(preview.overflow, TextOverflow.ellipsis);
    expect(find.text('Waiting on you'), findsOneWidget);
    expect(find.text('2 hours ago'), findsOneWidget);
  });

  testWidgets('search and the filter tabs narrow the list and a no-match card '
      'clears them', (tester) async {
    await pumpConversations(
      tester,
      api: FakeHomeApi(
        threads: [
          threadItem(
            'thread-mira',
            name: 'Mira Chen',
            body: 'Saturday at ten works.',
            lastMessageAt: DateTime.utc(2026, 12, 5, 11),
          ),
          threadItem(
            'thread-ravi',
            name: 'Ravi Menon',
            body: 'Dinner on Friday is booked.',
            lastMessageAt: DateTime.utc(2026, 12, 5, 10),
          ),
        ],
      ),
    );

    await tester.enterText(find.byType(TextField), 'dinner');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();

    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('Mira Chen'), findsNothing);

    await tester.tap(find.text('Closed'));
    await tester.pumpAndSettle();

    expect(find.text('No conversation matches.'), findsOneWidget);
    expect(find.text('Clear filters'), findsOneWidget);

    await tester.tap(find.text('Clear filters'));
    await tester.pumpAndSettle();

    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('Mira Chen'), findsOneWidget);
  });

  testWidgets('no conversation shows the declared illustration, headline, and '
      'Friends action', (tester) async {
    await pumpConversations(tester, api: FakeHomeApi());

    final image = tester.widget<Image>(find.byType(Image));
    expect(
      image.semanticLabel,
      'Two blank message cards with an empty gap between them',
    );
    expect(find.text('No conversations yet.'), findsOneWidget);
    expect(find.text('Find friends'), findsOneWidget);
  });

  testWidgets('a failed list fails inline with a retry and leaves search and '
      'filters usable', (tester) async {
    final api = FakeHomeApi(threadsError: true);

    await pumpConversations(tester, api: api);

    expect(
      find.text(
        'Conversations could not load. Check your connection and try again.',
      ),
      findsOneWidget,
    );
    expect(find.text('Try again'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);
    expect(find.text('Active'), findsOneWidget);

    final callsBeforeRetry = api.threadCalls;
    api.threadsError = false;
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();

    expect(api.threadCalls, callsBeforeRetry + 1);
  });

  testWidgets('offline shows the cached list and never calls the API', (
    tester,
  ) async {
    final cache = FakeHomeCache(
      threads: ThreadPage(
        items: [
          threadItem(
            'thread-cached',
            name: 'Ravi Menon',
            lastMessageAt: DateTime.utc(2026, 12, 5, 11),
          ),
        ],
      ),
    );
    final api = FakeHomeApi();

    await pumpConversations(
      tester,
      api: api,
      cache: cache,
      status: ConnectivityStatus.offline,
    );

    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(
      find.text('You\'re offline. Showing the last saved view.'),
      findsOneWidget,
    );
    expect(api.threadCalls, 0);
  });

  testWidgets('the list renders on a tablet', (tester) async {
    await pumpConversations(
      tester,
      size: const Size(900, 1200),
      api: FakeHomeApi(
        threads: [
          threadItem(
            'thread-1',
            name: 'Ravi Menon',
            lastMessageAt: DateTime.utc(2026, 12, 5, 11),
          ),
        ],
      ),
    );

    expect(find.text('Conversations'), findsWidgets);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.byType(NavigationRail), findsOneWidget);
  });

  testWidgets('the list survives the largest text scale', (tester) async {
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

    await pumpConversations(
      tester,
      api: FakeHomeApi(
        threads: [
          threadItem(
            'thread-1',
            name: 'Ravi Menon',
            waitingForOwner: true,
            lastMessageAt: DateTime.utc(2026, 12, 5, 11),
          ),
        ],
      ),
    );

    await tester.scrollUntilVisible(
      find.text('Ravi Menon'),
      200,
      scrollable: find.byType(Scrollable).first,
    );

    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('Waiting on you'), findsOneWidget);
  });

  testWidgets('opening a row reports thread_opened with the thread kind', (
    tester,
  ) async {
    final telemetry = RecordingTelemetryClient();

    await pumpConversations(
      tester,
      api: FakeHomeApi(
        threads: [
          threadItem(
            'thread-1',
            name: 'Ravi Menon',
            kind: 'owner_shadow',
            lastMessageAt: DateTime.utc(2026, 12, 5, 11),
          ),
        ],
      ),
      telemetry: telemetry,
    );

    await tester.tap(find.text('Ravi Menon'));
    await tester.pumpAndSettle();

    expect(telemetry.events, hasLength(1));
    expect(telemetry.events.first.name, 'thread_opened');
    expect(telemetry.events.first.properties['kind'], 'owner_shadow');
  });
}
