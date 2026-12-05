import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:umbra/app/app.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/core/telemetry/telemetry_providers.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';

import '../../core/support/fakes.dart';
import '../home/support/home_fakes.dart' as home;
import 'support/thread_fakes.dart';

/// Boots the signed-in app and opens Screen 8 from Conversations, proving the
/// route and the shell composition the feature module contributes.
void main() {
  testWidgets('opens a thread from Conversations inside the signed-in shell', (
    tester,
  ) async {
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
          connectivityStatusProvider.overrideWithValue(
            const AsyncData(ConnectivityStatus.online),
          ),
          homeApiProvider.overrideWithValue(
            home.FakeHomeApi(threads: [home.threadItem('thread-1')]),
          ),
          homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
          homeNowProvider.overrideWithValue(threadTestNow),
          threadApiProvider.overrideWithValue(FakeThreadApi()),
          threadCacheProvider.overrideWithValue(FakeThreadCache()),
          outboxStoreProvider.overrideWithValue(MemoryOutboxStore()),
          threadNowProvider.overrideWithValue(threadTestNow),
          telemetryClientProvider.overrideWithValue(
            home.RecordingTelemetryClient(),
          ),
        ],
        child: const UmbraApp(),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.text('Conversations'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Ravi Menon'));
    await tester.pumpAndSettle();

    expect(find.text('Saturday at ten works for both of us.'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsWidgets);
    // The thread is a Conversations drill-down, not a root route: the shell
    // stays in place with its bottom navigation.
    expect(find.text('Home'), findsOneWidget);

    await tester.tap(find.byTooltip('All conversations'));
    await tester.pumpAndSettle();
    expect(find.text('Conversations'), findsWidgets);
  });
}
