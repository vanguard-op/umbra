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
import 'package:umbra/features/settings/data/settings_providers.dart';

import '../../core/support/fakes.dart';
import '../settings/support/settings_fakes.dart';
import 'support/home_fakes.dart';

final _now = DateTime.utc(2026, 12, 5, 12);

Future<void> pumpHome(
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
        settingsApiProvider.overrideWithValue(FakeSettingsApi()),
        settingsCacheProvider.overrideWithValue(
          FakeSettingsCache(profile: settingsUser()),
        ),
        if (telemetry != null)
          telemetryClientProvider.overrideWithValue(telemetry),
      ],
      child: const UmbraApp(),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('the soonest decision owns the first view and only recent '
      'active threads are listed', (tester) async {
    final api = FakeHomeApi(
      approvals: [
        approvalItem(
          'approval-late',
          threadId: 'thread-late',
          description: 'Book the later table',
          expiresAt: DateTime.utc(2026, 12, 6, 12),
        ),
        approvalItem(
          'approval-soon',
          threadId: 'thread-soon',
          description: 'Confirm the deposit',
          expiresAt: DateTime.utc(2026, 12, 5, 18),
        ),
      ],
      threads: [
        threadItem(
          'thread-recent',
          name: 'Ravi Menon',
          body: 'Saturday at ten works for both of us.',
          lastMessageAt: DateTime.utc(2026, 12, 5, 11),
        ),
        threadItem(
          'thread-old',
          name: 'Mira Chen',
          body: 'Old plan',
          lastMessageAt: DateTime.utc(2026, 11, 20, 11),
        ),
      ],
    );

    await pumpHome(tester, api: api);

    expect(find.text('Welcome back, Dana Whitfield'), findsOneWidget);
    expect(find.text('Needs your decision'), findsOneWidget);
    expect(find.text('Confirm the deposit'), findsOneWidget);
    expect(find.text('Book the later table'), findsNothing);
    expect(find.text('Expires in 6 hours'), findsOneWidget);
    expect(find.text('Review approvals (2)'), findsOneWidget);
    expect(
      tester.getTopLeft(find.text('Needs your decision')).dy,
      lessThan(tester.getTopLeft(find.text('Active threads')).dy),
    );

    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('Saturday at ten works for both of us.'), findsOneWidget);
    expect(find.text('Mira Chen'), findsNothing);
  });

  testWidgets('nothing waiting shows the declared empty state with one '
      'invite action', (tester) async {
    await pumpHome(tester, api: FakeHomeApi());

    expect(find.text('Nothing needs you yet.'), findsOneWidget);
    expect(find.text('Invite a friend'), findsOneWidget);
    expect(find.text('Active threads'), findsNothing);
  });

  testWidgets('the approvals section fails inline while threads stay usable', (
    tester,
  ) async {
    final api = FakeHomeApi(
      approvalsError: true,
      threads: [
        threadItem('thread-1', lastMessageAt: DateTime.utc(2026, 12, 5, 11)),
      ],
    );

    await pumpHome(tester, api: api);

    expect(
      find.text(
        'Approvals could not load. Check your connection and try again.',
      ),
      findsOneWidget,
    );
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);

    api.approvalsError = false;
    await tester.tap(find.text('Try again'));
    await tester.pumpAndSettle();

    expect(api.approvalCalls, 2);
  });

  testWidgets('the threads section fails inline while the decision card stays '
      'usable', (tester) async {
    final api = FakeHomeApi(
      threadsError: true,
      approvals: [
        approvalItem(
          'approval-1',
          threadId: 'thread-1',
          description: 'Confirm the deposit',
        ),
      ],
    );

    await pumpHome(tester, api: api);

    expect(
      find.text(
        'Active threads could not load. Check your connection and try again.',
      ),
      findsOneWidget,
    );
    expect(find.text('Review approvals'), findsOneWidget);
  });

  testWidgets('an empty recent window keeps the decision card and links to '
      'Friends', (tester) async {
    await pumpHome(
      tester,
      api: FakeHomeApi(
        approvals: [
          approvalItem(
            'approval-1',
            threadId: 'thread-1',
            description: 'Confirm the deposit',
          ),
        ],
        threads: [
          threadItem(
            'thread-old',
            lastMessageAt: DateTime.utc(2026, 11, 20, 11),
          ),
        ],
      ),
    );

    expect(
      find.text('No conversation in the last seven days.'),
      findsOneWidget,
    );
    expect(find.text('See your friends'), findsOneWidget);
  });

  testWidgets('offline shows the cached summary and never calls the API', (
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
      approvals: ApprovalPage(
        items: [
          approvalItem(
            'approval-cached',
            description: 'Confirm the cached deposit',
          ),
        ],
      ),
    );
    final api = FakeHomeApi();

    await pumpHome(
      tester,
      api: api,
      cache: cache,
      status: ConnectivityStatus.offline,
    );

    expect(find.text('Confirm the cached deposit'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(
      find.text('You\'re offline. Showing the last saved view.'),
      findsOneWidget,
    );
    expect(api.threadCalls, 0);
    expect(api.approvalCalls, 0);
  });

  testWidgets('the decision card and active threads render on a tablet in '
      'dark mode', (tester) async {
    tester.platformDispatcher.platformBrightnessTestValue = Brightness.dark;
    addTearDown(tester.platformDispatcher.clearPlatformBrightnessTestValue);

    await pumpHome(
      tester,
      size: const Size(900, 1200),
      api: FakeHomeApi(
        approvals: [
          approvalItem(
            'approval-1',
            threadId: 'thread-1',
            description: 'Confirm the deposit',
          ),
        ],
        threads: [
          threadItem('thread-1', lastMessageAt: DateTime.utc(2026, 12, 5, 11)),
        ],
      ),
    );

    expect(find.text('Confirm the deposit'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
    expect(find.text('Needs your decision'), findsOneWidget);
  });

  testWidgets('the composed screen survives the largest text scale', (
    tester,
  ) async {
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

    await pumpHome(
      tester,
      api: FakeHomeApi(
        approvals: [
          approvalItem(
            'approval-1',
            threadId: 'thread-1',
            description: 'Confirm the deposit',
          ),
        ],
        threads: [
          threadItem('thread-1', lastMessageAt: DateTime.utc(2026, 12, 5, 11)),
        ],
      ),
    );

    expect(find.text('Confirm the deposit'), findsOneWidget);
    expect(find.text('Ravi Menon'), findsOneWidget);
  });

  testWidgets(
    'opening the decision reports thread_opened with the thread kind',
    (tester) async {
      final telemetry = RecordingTelemetryClient();

      await pumpHome(
        tester,
        api: FakeHomeApi(
          approvals: [
            approvalItem(
              'approval-1',
              threadId: 'thread-paused',
              description: 'Confirm the deposit',
            ),
          ],
          threads: [
            threadItem(
              'thread-paused',
              status: 'paused',
              kind: 'owner_shadow',
              lastMessageAt: DateTime.utc(2026, 11, 20, 11),
            ),
          ],
        ),
        telemetry: telemetry,
      );

      await tester.tap(find.text('Review approvals'));
      await tester.pumpAndSettle();

      expect(telemetry.events, hasLength(1));
      expect(telemetry.events.first.name, 'thread_opened');
      expect(telemetry.events.first.properties['kind'], 'owner_shadow');
    },
  );

  testWidgets('the settings action opens Screen 18', (tester) async {
    await pumpHome(tester, api: FakeHomeApi());

    await tester.tap(find.byTooltip('Settings'));
    await tester.pumpAndSettle();

    expect(find.text('Your profile'), findsOneWidget);
    expect(find.text('Settings'), findsOneWidget);
  });
}
