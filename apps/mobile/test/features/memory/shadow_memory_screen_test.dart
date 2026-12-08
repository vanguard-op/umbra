import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/memory/data/memory_models.dart';
import 'package:umbra/features/memory/presentation/shadow_memory_screen.dart';
import 'package:umbra/theme/generated/umbra_tokens.dart';

import 'support/memory_fakes.dart';
import 'support/screen_harness.dart';

void main() {
  testWidgets('renders a memory statement, kind, source, and update time', (
    tester,
  ) async {
    final api = FakeMemoryApi(
      memories: [
        shadowMemory(
          'memory-1',
          content: 'Prefers morning calls.',
          sourceThreadId: 'thread-1',
        ),
      ],
    );

    await pumpMemoryScreen(tester, api: api);

    expect(find.text('Prefers morning calls.'), findsOneWidget);
    expect(find.text('Preference'), findsOneWidget);
    expect(find.text('From a conversation'), findsOneWidget);
    expect(find.text('Open conversation'), findsOneWidget);
    expect(find.textContaining('Updated'), findsOneWidget);
  });

  testWidgets('empty memory offers the add action', (tester) async {
    await pumpMemoryScreen(tester, api: FakeMemoryApi());

    expect(find.text('Your shadow has no memory yet.'), findsOneWidget);
    expect(find.text('Add a memory'), findsOneWidget);
  });

  testWidgets('a failed read shows an inline retry', (tester) async {
    await pumpMemoryScreen(
      tester,
      api: FakeMemoryApi(listFailure: const NetworkFailure()),
    );

    expect(
      find.text('Memory could not load. Check your connection and try again.'),
      findsOneWidget,
    );
    expect(find.text('Try again'), findsOneWidget);
  });

  testWidgets('offline shows cached memories and disables editing', (
    tester,
  ) async {
    final cache = FakeMemoryCache(
      page: ShadowMemoryPage(
        items: [shadowMemory('memory-1')],
        nextCursor: null,
      ),
    );

    await pumpMemoryScreen(tester, cache: cache, online: false);

    expect(
      find.text(
        'Showing the memories from your last visit. Editing resumes when you reconnect.',
      ),
      findsOneWidget,
    );
    final add = tester.widget<IconButton>(find.byType(IconButton));
    expect(add.onPressed, isNull);
  });

  testWidgets('adding a memory sends the statement and confirms it', (
    tester,
  ) async {
    final api = FakeMemoryApi();
    await pumpMemoryScreen(tester, api: api);

    await tester.tap(find.byTooltip('Add memory'));
    await tester.pumpAndSettle();
    expect(find.text('Add a memory'), findsWidgets);

    await tester.enterText(
      find.byType(TextField),
      'Prefers tea in the afternoon.',
    );
    await tester.pump();
    await tester.ensureVisible(find.text('Save memory'));
    await tester.tap(find.widgetWithText(UmbraButton, 'Save memory'));
    await tester.pumpAndSettle();

    expect(api.createCalls, 1);
    expect(api.lastCreatedContent, 'Prefers tea in the afternoon.');
    expect(find.text('Memory saved.'), findsOneWidget);
  });

  testWidgets('a statement above 500 characters keeps Save disabled', (
    tester,
  ) async {
    await pumpMemoryScreen(tester, api: FakeMemoryApi());

    await tester.tap(find.byTooltip('Add memory'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'a' * 501);
    await tester.pump();

    expect(find.text('501 of 500 characters'), findsOneWidget);
    expect(
      find.text('Shorten this to 500 characters or fewer.'),
      findsOneWidget,
    );
    expect(
      tester
          .widget<UmbraButton>(find.widgetWithText(UmbraButton, 'Save memory'))
          .onPressed,
      isNull,
    );
  });

  testWidgets('deleting a memory confirms and reports the removal', (
    tester,
  ) async {
    final api = FakeMemoryApi(
      memories: [shadowMemory('memory-1', content: 'Prefers morning calls.')],
    );
    await pumpMemoryScreen(tester, api: api);

    await tester.tap(find.text('Prefers morning calls.'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Delete memory'));
    await tester.tap(find.widgetWithText(TextButton, 'Delete memory'));
    await tester.pumpAndSettle();

    expect(find.text('Delete this memory?'), findsOneWidget);
    await tester.tap(
      find.descendant(
        of: find.byType(AlertDialog),
        matching: find.text('Delete memory'),
      ),
    );
    await tester.pumpAndSettle();

    expect(api.deletedIds, contains('memory-1'));
    expect(find.text('Memory deleted.'), findsOneWidget);
    expect(find.text('Prefers morning calls.'), findsNothing);
  });

  testWidgets('a proposed memory shows the Proposed badge and confirms from '
      'the editor', (tester) async {
    final api = FakeMemoryApi(
      memories: [
        shadowMemory(
          'memory-1',
          content: 'Prefers morning calls.',
          status: 'proposed',
          sourceThreadId: 'thread-1',
        ),
      ],
    );
    await pumpMemoryScreen(tester, api: api);

    expect(find.text('Proposed'), findsOneWidget);
    expect(find.text('Prefers morning calls.'), findsOneWidget);

    await tester.tap(find.text('Prefers morning calls.'));
    await tester.pumpAndSettle();

    expect(find.text('Confirm memory'), findsOneWidget);
    await tester.tap(find.widgetWithText(UmbraButton, 'Confirm memory'));
    await tester.pumpAndSettle();

    expect(api.lastUpdatedStatus, 'active');
    expect(find.text('Memory saved.'), findsOneWidget);
  });

  testWidgets('tablet width composes the memory list without overflow', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(1024, 768);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    final api = FakeMemoryApi(
      memories: [shadowMemory('memory-1', sourceThreadId: 'thread-1')],
    );
    await pumpMemoryScreen(
      tester,
      api: api,
      deviceClass: UmbraDeviceClass.tablet,
    );

    expect(find.byType(ShadowMemoryScreen), findsOneWidget);
    expect(find.text('Prefers morning calls.'), findsOneWidget);
  });

  testWidgets('renders the memory canvas in dark mode', (tester) async {
    final api = FakeMemoryApi(
      memories: [shadowMemory('memory-1', sourceThreadId: 'thread-1')],
    );
    await pumpMemoryScreen(tester, api: api, dark: true);

    expect(find.text('Prefers morning calls.'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
