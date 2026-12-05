import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/app/app.dart';
import 'package:umbra/app/router/app_router.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/memory/data/memory_models.dart';
import 'package:umbra/features/memory/data/memory_providers.dart';

import '../../core/support/fakes.dart';
import '../home/support/home_fakes.dart' as home;
import 'support/memory_fakes.dart';

Future<void> pumpMemory(
  WidgetTester tester, {
  required FakeMemoryApi api,
  FakeMemoryCache? cache,
  ConnectivityStatus status = ConnectivityStatus.online,
}) async {
  tester.view.physicalSize = const Size(390, 844);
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
        memoryApiProvider.overrideWithValue(api),
        memoryCacheProvider.overrideWithValue(cache ?? FakeMemoryCache()),
        homeApiProvider.overrideWithValue(home.FakeHomeApi()),
        homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
        homeNowProvider.overrideWithValue(memoryTestNow),
        telemetryClientProvider.overrideWithValue(
          home.RecordingTelemetryClient(),
        ),
      ],
      child: const UmbraApp(),
    ),
  );
  await tester.pumpAndSettle();

  final container = ProviderScope.containerOf(
    tester.element(find.byType(UmbraApp)),
  );
  container.read(appRouterProvider).go('/settings/memory');
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('a row leads with the statement and shows kind, status, and '
      'source', (tester) async {
    await pumpMemory(
      tester,
      api: FakeMemoryApi(
        memories: [
          shadowMemory(
            'memory-1',
            kind: 'preference',
            content: 'Prefers morning calls.',
            sourceThreadId: 'thread-1',
            status: 'proposed',
          ),
          shadowMemory(
            'memory-2',
            kind: 'fact',
            content: 'Has a standing Friday plan.',
          ),
        ],
      ),
    );

    expect(find.text('Prefers morning calls.'), findsOneWidget);
    expect(find.text('Has a standing Friday plan.'), findsOneWidget);
    expect(find.text('Preference'), findsOneWidget);
    expect(find.text('Proposed'), findsOneWidget);
    expect(find.text('From a conversation'), findsOneWidget);
  });

  testWidgets('an empty list shows the declared empty state and add action', (
    tester,
  ) async {
    await pumpMemory(tester, api: FakeMemoryApi());

    expect(find.text('Your shadow has no memory yet.'), findsOneWidget);
    expect(find.text('Add a memory'), findsOneWidget);
  });

  testWidgets('a failed read shows the inline error and retries', (
    tester,
  ) async {
    final api = FakeMemoryApi(
      memories: [shadowMemory('memory-1')],
      listFailure: const NetworkFailure(),
    );
    await pumpMemory(tester, api: api);

    expect(
      find.text('Memory could not load. Check your connection and try again.'),
      findsOneWidget,
    );
    api.listFailure = null;
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();

    expect(api.listCalls, 2);
    expect(find.text('Prefers morning calls.'), findsOneWidget);
  });

  testWidgets('offline shows the cached list and disables editing', (
    tester,
  ) async {
    final cache = FakeMemoryCache(
      page: ShadowMemoryPage(
        items: [shadowMemory('memory-1')],
        nextCursor: null,
      ),
    );
    await pumpMemory(
      tester,
      api: FakeMemoryApi(),
      cache: cache,
      status: ConnectivityStatus.offline,
    );

    expect(find.textContaining("You're offline."), findsOneWidget);
    expect(find.text('Prefers morning calls.'), findsOneWidget);
    final add = tester.widget<OutlinedButton>(
      find.widgetWithText(OutlinedButton, 'Add memory'),
    );
    expect(add.onPressed, isNull);
  });

  testWidgets(
    'adding a memory closes the sheet and shows the saved statement',
    (tester) async {
      final api = FakeMemoryApi();
      await pumpMemory(tester, api: api);

      await tester.tap(find.widgetWithText(OutlinedButton, 'Add memory'));
      await tester.pumpAndSettle();
      expect(find.text('Add a memory'), findsWidgets);

      await tester.enterText(
        find.byKey(const ValueKey('memory-content')),
        'Prefers a quiet table.',
      );
      await tester.pump();
      await tester.tap(find.byKey(const ValueKey('memory-save')));
      await tester.pumpAndSettle();

      expect(api.createCalls, 1);
      expect(api.lastCreatedContent, 'Prefers a quiet table.');
      expect(find.text('Prefers a quiet table.'), findsOneWidget);
      expect(find.text('Memory saved.'), findsOneWidget);
    },
  );

  testWidgets('confirming a proposed memory sends the active status', (
    tester,
  ) async {
    final api = FakeMemoryApi(
      memories: [
        shadowMemory('memory-1', status: 'proposed', content: 'Avoids calls.'),
      ],
    );
    await pumpMemory(tester, api: api);

    await tester.tap(find.byKey(const ValueKey('memory-row-memory-1')));
    await tester.pumpAndSettle();
    expect(find.text('Proposed'), findsWidgets);
    expect(find.text('Confirm memory'), findsOneWidget);

    await tester.tap(find.byKey(const ValueKey('memory-save')));
    await tester.pumpAndSettle();

    expect(api.updateCalls, 1);
    expect(api.lastUpdatedStatus, 'active');
    expect(find.text('Proposed'), findsNothing);
  });

  testWidgets('a statement over 500 characters disables save', (tester) async {
    await pumpMemory(tester, api: FakeMemoryApi());

    await tester.tap(find.widgetWithText(OutlinedButton, 'Add memory'));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byKey(const ValueKey('memory-content')),
      'a' * 501,
    );
    await tester.pump();

    expect(
      find.text('Shorten this to 500 characters or fewer.'),
      findsOneWidget,
    );
    expect(
      tester
          .widget<FilledButton>(find.byKey(const ValueKey('memory-save')))
          .onPressed,
      isNull,
    );
  });

  testWidgets('the list renders on a tablet in dark mode', (tester) async {
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    addTearDown(tester.platformDispatcher.clearPlatformBrightnessTestValue);
    tester.view.physicalSize = const Size(900, 1200);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          sessionStateProvider.overrideWithValue(
            AsyncData(SignedIn(testUser(displayName: 'Dana Whitfield'))),
          ),
          connectivityStatusProvider.overrideWithValue(
            const AsyncData(ConnectivityStatus.online),
          ),
          memoryApiProvider.overrideWithValue(
            FakeMemoryApi(
              memories: [
                shadowMemory(
                  'memory-1',
                  content: 'Prefers morning calls.',
                  sourceThreadId: 'thread-1',
                ),
              ],
            ),
          ),
          memoryCacheProvider.overrideWithValue(FakeMemoryCache()),
          homeApiProvider.overrideWithValue(home.FakeHomeApi()),
          homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
          homeNowProvider.overrideWithValue(memoryTestNow),
          telemetryClientProvider.overrideWithValue(
            home.RecordingTelemetryClient(),
          ),
        ],
        child: const UmbraApp(),
      ),
    );
    await tester.pumpAndSettle();
    final container = ProviderScope.containerOf(
      tester.element(find.byType(UmbraApp)),
    );
    container.read(appRouterProvider).go('/settings/memory');
    await tester.pumpAndSettle();

    expect(find.text('Prefers morning calls.'), findsOneWidget);
    expect(find.text('From a conversation'), findsOneWidget);
  });

  testWidgets('the list survives the largest text scale', (tester) async {
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

    await pumpMemory(
      tester,
      api: FakeMemoryApi(
        memories: [shadowMemory('memory-1', content: 'Prefers morning calls.')],
      ),
    );

    expect(find.text('Prefers morning calls.'), findsOneWidget);
  });

  testWidgets('deleting a memory removes it and confirms the effect', (
    tester,
  ) async {
    final api = FakeMemoryApi(
      memories: [shadowMemory('memory-1', content: 'Avoids calls.')],
    );
    await pumpMemory(tester, api: api);

    await tester.tap(find.byKey(const ValueKey('memory-row-memory-1')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('memory-delete')));
    await tester.pumpAndSettle();

    expect(find.text('Delete this memory?'), findsOneWidget);
    await tester.tap(find.widgetWithText(FilledButton, 'Delete memory'));
    await tester.pumpAndSettle();

    expect(api.deleteCalls, 1);
    expect(api.deletedIds.single, 'memory-1');
    expect(find.text('Avoids calls.'), findsNothing);
    expect(find.text('Memory deleted.'), findsOneWidget);
  });
}
