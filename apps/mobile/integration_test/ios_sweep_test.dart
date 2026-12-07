// Launches the real app on an iOS simulator and captures every declared mobile
// screen and state at both device classes and both themes (NFR-030, Screens
// 1-18, apps/mobile/AGENTS.md).
//
// .github/workflows/ios.yml runs this file through `flutter drive`; the driver
// in test_driver/integration_test.dart writes each PNG to
// $UMBRA_SWEEP_OUTPUT/<device class>-<mode>-<state>.png.
//
// The app boots through its real root widget, router, theme, and guard. Only
// the data boundaries are replaced with the same fakes the widget tests use,
// so no network, secure-store, or passkey prompt runs during a capture.
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:umbra/app/app.dart';
import 'package:umbra/app/router/app_route.dart';
import 'package:umbra/app/router/app_router.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/activity/data/activity_models.dart';
import 'package:umbra/features/activity/data/activity_providers.dart';
import 'package:umbra/features/activity/presentation/action_detail_screen.dart';
import 'package:umbra/features/connections/data/connections_providers.dart';
import 'package:umbra/features/friends/data/friends_providers.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/memory/data/memory_providers.dart';
import 'package:umbra/features/onboarding/data/onboarding_providers.dart';
import 'package:umbra/features/policy/data/policy_providers.dart';
import 'package:umbra/features/settings/data/settings_providers.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/l10n/app_localizations.dart';
import 'package:umbra/main.dart' as app;
import 'package:umbra/theme/generated/umbra_tokens.dart';

import '../test/core/support/fakes.dart' as core;
import '../test/features/activity/support/activity_fakes.dart' as activity;
import '../test/features/connections/support/connections_fakes.dart'
    as connections;
import '../test/features/friends/support/friends_fakes.dart' as friends;
import '../test/features/home/support/home_fakes.dart' as home;
import '../test/features/memory/support/memory_fakes.dart' as memory;
import '../test/features/onboarding/support/onboarding_fakes.dart'
    as onboarding;
import '../test/features/policy/support/policy_fakes.dart' as policy;
import '../test/features/settings/support/settings_fakes.dart' as settings;
import '../test/features/threads/support/thread_fakes.dart' as threads;

/// The fixed clock every data fake renders against.
final DateTime _sweepNow = DateTime.utc(2026, 12, 5, 12);

/// Screen 1's Error state: a return path the guard refuses to resume.
const String _welcomeUnresolved = '/welcome?from=https%3A%2F%2Fevil.example%2F';

void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('boots the real app', (tester) async {
    app.main();
    await _pumpFrames(tester, 24);
    expect(find.byType(UmbraApp), findsOneWidget);
    expect(tester.takeException(), isNull);
    if (Platform.isIOS || Platform.isAndroid) {
      await binding.takeScreenshot('${_deviceClass(tester)}-launch');
    }
  });

  for (final dark in [false, true]) {
    for (final sweepCase in _cases) {
      final mode = dark ? 'dark' : 'light';
      testWidgets('$mode ${sweepCase.name}', (tester) async {
        await _capture(tester, binding, sweepCase, dark: dark);
      });
    }
  }
}

/// Renders one declared state through the real app and records the frame.
Future<void> _capture(
  WidgetTester tester,
  IntegrationTestWidgetsFlutterBinding binding,
  _SweepCase sweepCase, {
  required bool dark,
}) async {
  tester.platformDispatcher.platformBrightnessTestValue = dark
      ? Brightness.dark
      : Brightness.light;
  addTearDown(tester.platformDispatcher.clearPlatformBrightnessTestValue);

  final session = sweepCase.signedIn
      ? AsyncData<SessionState>(SignedIn(core.testUser()))
      : const AsyncData<SessionState>(SignedOut());

  final container = ProviderContainer(
    overrides: <Override>[
      sessionStateProvider.overrideWithValue(session),
      connectivityStatusProvider.overrideWithValue(
        AsyncData(
          sweepCase.online
              ? ConnectivityStatus.online
              : ConnectivityStatus.offline,
        ),
      ),
      isOnlineProvider.overrideWithValue(sweepCase.online),
      if (sweepCase.onboardingScreen) ..._onboardingOverrides(sweepCase),
      ...?sweepCase.overrides?.call(),
    ],
  );
  addTearDown(container.dispose);

  // Start the real router at the destination before the first frame so the
  // signed-in redirect never builds an unrelated screen on the way.
  final router = container.read(appRouterProvider);
  router.go(sweepCase.location);

  await tester.pumpWidget(
    UncontrolledProviderScope(container: container, child: const UmbraApp()),
  );
  await _pumpFrames(tester, 30);

  // A state whose evidence is produced by an interaction (a refused refund)
  // or sits below the fold (the edited plan) is driven before the capture.
  if (sweepCase.arrange != null) {
    await sweepCase.arrange!(tester);
    await _pumpFrames(tester, 16);
  }

  expect(
    tester.takeException(),
    isNull,
    reason:
        'The ${sweepCase.name} frame rendered an exception; a RenderFlex '
        'overflow or a failed provider is a failed state (NFR-030).',
  );

  // A Linux host has no simulator screenshot channel; it still runs every
  // frame assertion through `flutter test integration_test`.
  if (Platform.isIOS || Platform.isAndroid) {
    await binding.takeScreenshot(
      '${_deviceClass(tester)}-${dark ? 'dark' : 'light'}-${sweepCase.name}',
    );
  }

  await tester.pumpWidget(const SizedBox.shrink());
  await tester.pump();
}

List<Override> _onboardingOverrides(_SweepCase sweepCase) {
  return <Override>[
    onboardingApiProvider.overrideWithValue(onboarding.FakeOnboardingApi()),
    onboardingPasskeyProvider.overrideWithValue(
      onboarding.FakePasskeyAuthenticator(),
    ),
    profilePhotoPickerProvider.overrideWithValue(
      onboarding.FakeProfilePhotoPicker(),
    ),
    timeZoneServiceProvider.overrideWithValue(onboarding.FakeTimeZoneService()),
    onboardingDraftStoreProvider.overrideWithValue(onboarding.FakeDraftStore()),
    onboardingSessionProvider.overrideWithValue(
      onboarding.FakeOnboardingSession(
        user: sweepCase.signedIn ? core.testUser() : null,
      ),
    ),
  ];
}

/// Frames are pumped in bounded steps so a periodic timer (a countdown, a
/// skeleton) can never hang the sweep the way pumpAndSettle would.
Future<void> _pumpFrames(WidgetTester tester, [int count = 12]) async {
  for (var index = 0; index < count; index++) {
    await tester.pump(const Duration(milliseconds: 50));
  }
}

/// The device class the running simulator belongs to, from its width.
String _deviceClass(WidgetTester tester) {
  final width = tester.view.physicalSize.width / tester.view.devicePixelRatio;
  return umbraDeviceClassForWidth(width).name;
}

/// One declared screen state and the data boundary it renders against.
class _SweepCase {
  _SweepCase({
    required this.name,
    required this.location,
    required this.signedIn,
    this.onboardingScreen = false,
    this.online = true,
    this.overrides,
    this.arrange,
  });

  final String name;
  final String location;
  final bool signedIn;
  final bool onboardingScreen;
  final bool online;
  final List<Override> Function()? overrides;
  final Future<void> Function(WidgetTester tester)? arrange;
}

/// A purchase fixture for Screen 16's Stripe states.
ActivityAction _purchaseAction({
  String id = 'action-1',
  String status = 'executed',
  bool reversible = true,
  int costCents = 1299,
  List<ActionVersion>? versions,
  String? failureReason,
}) {
  return activity.activityAction(
    id,
    status: status,
    category: 'purchase',
    targetService: 'stripe',
    description: 'Buy the drafting tablet',
    reversible: reversible,
    costCents: costCents,
    merchant: 'Acme Supply',
    versions: versions,
    failureReason: failureReason,
  );
}

/// The proposed and approved snapshots Screen 16's Edited state shows.
List<ActionVersion> _editedPurchaseVersions() {
  final proposedAt = DateTime.utc(2026, 12, 5, 9);
  final approvedAt = DateTime.utc(2026, 12, 5, 10);
  return [
    activity.activityVersion(
      'proposed',
      versionNumber: 1,
      category: 'purchase',
      description: 'Buy the drafting tablet',
      parameters: const PurchaseParameters(
        merchant: 'Acme Supply',
        amountCents: 1499,
        currency: 'USD',
      ),
      costCents: 1499,
      createdAt: proposedAt,
    ),
    activity.activityVersion(
      'approved',
      versionNumber: 2,
      category: 'purchase',
      description: 'Buy the drafting tablet',
      parameters: const PurchaseParameters(
        merchant: 'Acme Supply',
        amountCents: 1299,
        currency: 'USD',
      ),
      costCents: 1299,
      createdAt: approvedAt,
    ),
  ];
}

/// Scrolls the detail to the version history the Edited state is about.
Future<void> _showVersionHistory(WidgetTester tester) async {
  final l10n = AppLocalizations.of(
    tester.element(find.byType(ActionDetailScreen)),
  );
  await tester.ensureVisible(find.text(l10n.actionDetailVersionsHeading));
  await tester.drag(find.byType(Scrollable).first, const Offset(0, -280));
}

/// A refused refund: the action stays executed and the recovery note shows.
Future<void> _rejectRefund(WidgetTester tester) async {
  final l10n = AppLocalizations.of(
    tester.element(find.byType(ActionDetailScreen)),
  );
  await tester.ensureVisible(find.text(l10n.actionDetailRefundAction));
  await tester.tap(find.text(l10n.actionDetailRefundAction));
  await _pumpFrames(tester, 6);
  await tester.tap(
    find.widgetWithText(TextButton, l10n.actionDetailRefundConfirm),
  );
  await _pumpFrames(tester, 16);
}

final List<_SweepCase> _cases = <_SweepCase>[
  // Screens 1-5: the signed-out entry and onboarding (Flow 1).
  _SweepCase(
    name: '01-welcome-default',
    location: AppRoute.welcome.path,
    signedIn: false,
    onboardingScreen: true,
  ),
  _SweepCase(
    name: '01-welcome-offline',
    location: AppRoute.welcome.path,
    signedIn: false,
    onboardingScreen: true,
    online: false,
  ),
  _SweepCase(
    name: '01-welcome-error',
    location: _welcomeUnresolved,
    signedIn: false,
    onboardingScreen: true,
  ),
  _SweepCase(
    name: '02-age-default',
    location: AppRoute.age.path,
    signedIn: false,
    onboardingScreen: true,
  ),
  _SweepCase(
    name: '03-create-account-default',
    location: AppRoute.signUp.path,
    signedIn: false,
    onboardingScreen: true,
  ),
  _SweepCase(
    name: '04-profile-default',
    location: AppRoute.profile.path,
    signedIn: true,
    onboardingScreen: true,
  ),
  _SweepCase(
    name: '05-shadow-intro-default',
    location: AppRoute.shadowIntro.path,
    signedIn: true,
    onboardingScreen: true,
  ),

  // Screens 6-8: Home, Conversations, Thread (Flow 3).
  _SweepCase(
    name: '06-home-default',
    location: AppRoute.home.path,
    signedIn: true,
    overrides: () => <Override>[
      homeApiProvider.overrideWithValue(
        home.FakeHomeApi(
          threads: [home.threadItem('thread-1', name: 'Ravi Menon')],
          approvals: [home.approvalItem('approval-1')],
          actions: [home.homeAction('action-1')],
        ),
      ),
      homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
      homeNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '06-home-empty',
    location: AppRoute.home.path,
    signedIn: true,
    overrides: () => <Override>[
      homeApiProvider.overrideWithValue(home.FakeHomeApi()),
      homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
      homeNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '06-home-error',
    location: AppRoute.home.path,
    signedIn: true,
    overrides: () => <Override>[
      homeApiProvider.overrideWithValue(
        home.FakeHomeApi(approvalsError: true, threadsError: true),
      ),
      homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
      homeNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '07-conversations-default',
    location: AppRoute.conversations.path,
    signedIn: true,
    overrides: () => <Override>[
      homeApiProvider.overrideWithValue(
        home.FakeHomeApi(
          threads: [
            home.threadItem('thread-1', name: 'Ravi Menon'),
            home.threadItem(
              'thread-2',
              name: 'Maya Chen',
              waitingForOwner: true,
              lastMessageAt: DateTime.utc(2026, 12, 4, 9),
            ),
          ],
        ),
      ),
      homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
      homeNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '07-conversations-empty',
    location: AppRoute.conversations.path,
    signedIn: true,
    overrides: () => <Override>[
      homeApiProvider.overrideWithValue(home.FakeHomeApi()),
      homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
      homeNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '07-conversations-error',
    location: AppRoute.conversations.path,
    signedIn: true,
    overrides: () => <Override>[
      homeApiProvider.overrideWithValue(home.FakeHomeApi(threadsError: true)),
      homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
      homeNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '08-thread-default',
    location: '/threads/thread-1',
    signedIn: true,
    overrides: () => <Override>[
      threadApiProvider.overrideWithValue(
        threads.FakeThreadApi(
          messages: [threads.threadItem()],
          approval: threads.threadApproval(),
        ),
      ),
      threadCacheProvider.overrideWithValue(threads.FakeThreadCache()),
      threadNowProvider.overrideWithValue(threads.threadTestNow),
      outboxStoreProvider.overrideWithValue(threads.MemoryOutboxStore()),
    ],
  ),
  _SweepCase(
    name: '08-thread-error',
    location: '/threads/thread-1',
    signedIn: true,
    overrides: () => <Override>[
      threadApiProvider.overrideWithValue(
        threads.FakeThreadApi(detailError: const NetworkFailure()),
      ),
      threadCacheProvider.overrideWithValue(threads.FakeThreadCache()),
      threadNowProvider.overrideWithValue(threads.threadTestNow),
      outboxStoreProvider.overrideWithValue(threads.MemoryOutboxStore()),
    ],
  ),
  _SweepCase(
    name: '08-thread-held-self-harm',
    location: '/threads/thread-1',
    signedIn: true,
    overrides: () => <Override>[
      threadApiProvider.overrideWithValue(
        threads.FakeThreadApi(
          messages: [
            threads.threadItem(
              message: threads.threadMessage(
                id: 'message-held',
                body: 'I do not want to be here any more.',
                status: 'held',
              ),
              hold: threads.threadHold(messageId: 'message-held'),
            ),
          ],
        ),
      ),
      threadCacheProvider.overrideWithValue(threads.FakeThreadCache()),
      threadNowProvider.overrideWithValue(threads.threadTestNow),
      outboxStoreProvider.overrideWithValue(threads.MemoryOutboxStore()),
    ],
  ),

  // Screens 9-11: Friends, Friend Requests, Invite (Flow 2).
  _SweepCase(
    name: '09-friends-default',
    location: '/friends',
    signedIn: true,
    overrides: () => <Override>[
      friendsApiProvider.overrideWithValue(
        friends.FakeFriendsApi(
          accepted: [
            friends.friendshipItem(
              'friendship-1',
              status: 'accepted',
              consent: 'persistent',
              name: 'Ravi Menon',
            ),
            friends.friendshipItem(
              'friendship-2',
              status: 'accepted',
              consent: 'none',
              name: 'Lina Park',
              counterpartId: 'user-3',
            ),
          ],
          pending: [friends.friendshipItem('friendship-3')],
          groups: [friends.friendGroup('group-1')],
        ),
      ),
      friendsCacheProvider.overrideWithValue(friends.FakeFriendsCache()),
      friendsNowProvider.overrideWithValue(friends.friendsTestNow),
    ],
  ),
  _SweepCase(
    name: '09-friends-empty',
    location: '/friends',
    signedIn: true,
    overrides: () => <Override>[
      friendsApiProvider.overrideWithValue(friends.FakeFriendsApi()),
      friendsCacheProvider.overrideWithValue(friends.FakeFriendsCache()),
      friendsNowProvider.overrideWithValue(friends.friendsTestNow),
    ],
  ),
  _SweepCase(
    name: '09-friends-error',
    location: '/friends',
    signedIn: true,
    overrides: () => <Override>[
      friendsApiProvider.overrideWithValue(
        friends.FakeFriendsApi(acceptedError: true),
      ),
      friendsCacheProvider.overrideWithValue(friends.FakeFriendsCache()),
      friendsNowProvider.overrideWithValue(friends.friendsTestNow),
    ],
  ),
  _SweepCase(
    name: '10-friend-requests-default',
    location: '/friends/requests',
    signedIn: true,
    overrides: () => <Override>[
      friendsApiProvider.overrideWithValue(
        friends.FakeFriendsApi(
          pending: [
            friends.friendshipItem('friendship-1'),
            friends.friendshipItem(
              'friendship-2',
              name: 'Lina Park',
              counterpartId: 'user-3',
            ),
          ],
        ),
      ),
      friendsCacheProvider.overrideWithValue(friends.FakeFriendsCache()),
      friendsNowProvider.overrideWithValue(friends.friendsTestNow),
    ],
  ),
  _SweepCase(
    name: '11-invite-default',
    location: '/friends/invite',
    signedIn: true,
    overrides: () => <Override>[
      friendsApiProvider.overrideWithValue(
        friends.FakeFriendsApi(
          invites: [
            friends.inviteEntity('invite-1', email: 'friend@example.com'),
          ],
        ),
      ),
      friendsCacheProvider.overrideWithValue(friends.FakeFriendsCache()),
      friendsNowProvider.overrideWithValue(friends.friendsTestNow),
    ],
  ),

  // Screens 12-13: Policy and the rule editor (FEAT-005).
  _SweepCase(
    name: '12-policy-default',
    location: '/settings/policy',
    signedIn: true,
    overrides: () => <Override>[
      policyApiProvider.overrideWithValue(
        policy.FakePolicyApi(
          rules: [
            policy.policyRule('rule-1', decision: 'ask'),
            policy.policyRule(
              'rule-2',
              actionCategory: 'purchases',
              spendLimitCents: 5000,
            ),
          ],
          scopes: policy.policyScopes(
            friendships: {'user-2': 'Ravi Menon'},
            groups: {'group-1': 'Close friends'},
          ),
        ),
      ),
      policyCacheProvider.overrideWithValue(policy.FakePolicyCache()),
      policyLocaleProvider.overrideWithValue('en-US'),
      policyTimeZoneProvider.overrideWithValue('Etc/UTC'),
    ],
  ),
  _SweepCase(
    name: '12-policy-empty',
    location: '/settings/policy',
    signedIn: true,
    overrides: () => <Override>[
      policyApiProvider.overrideWithValue(policy.FakePolicyApi()),
      policyCacheProvider.overrideWithValue(policy.FakePolicyCache()),
      policyLocaleProvider.overrideWithValue('en-US'),
      policyTimeZoneProvider.overrideWithValue('Etc/UTC'),
    ],
  ),
  _SweepCase(
    name: '12-policy-error',
    location: '/settings/policy',
    signedIn: true,
    overrides: () => <Override>[
      policyApiProvider.overrideWithValue(
        policy.FakePolicyApi(listFailure: const NetworkFailure()),
      ),
      policyCacheProvider.overrideWithValue(policy.FakePolicyCache()),
      policyLocaleProvider.overrideWithValue('en-US'),
      policyTimeZoneProvider.overrideWithValue('Etc/UTC'),
    ],
  ),
  _SweepCase(
    name: '13-rule-editor-default',
    location: '/settings/policy/rule-1',
    signedIn: true,
    overrides: () => <Override>[
      policyApiProvider.overrideWithValue(
        policy.FakePolicyApi(
          rules: [
            policy.policyRule(
              'rule-1',
              actionCategory: 'purchases',
              decision: 'ask',
              spendLimitCents: 5000,
              quietStart: '22:00',
              quietEnd: '07:00',
            ),
          ],
          scopes: policy.policyScopes(friendships: {'user-2': 'Ravi Menon'}),
        ),
      ),
      policyCacheProvider.overrideWithValue(policy.FakePolicyCache()),
      policyLocaleProvider.overrideWithValue('en-US'),
      policyTimeZoneProvider.overrideWithValue('Etc/UTC'),
    ],
  ),

  // Screens 14-18: Connections, Activity, Action Detail, Memory, Settings.
  _SweepCase(
    name: '14-connections-default',
    location: '/settings/connections',
    signedIn: true,
    overrides: () => <Override>[
      connectionsApiProvider.overrideWithValue(
        connections.FakeConnectionsApi(
          connections: [
            connections.connectionGrant(),
            connections.connectionGrant(
              id: 'connection-2',
              provider: 'stripe',
              scopes: 'payment_method purchases refunds',
            ),
          ],
        ),
      ),
      connectionsCacheProvider.overrideWithValue(
        connections.FakeConnectionsCache(),
      ),
      browserLauncherProvider.overrideWithValue(
        connections.FakeBrowserLauncher(),
      ),
    ],
  ),
  _SweepCase(
    name: '14-connections-empty',
    location: '/settings/connections',
    signedIn: true,
    overrides: () => <Override>[
      connectionsApiProvider.overrideWithValue(
        connections.FakeConnectionsApi(),
      ),
      connectionsCacheProvider.overrideWithValue(
        connections.FakeConnectionsCache(),
      ),
      browserLauncherProvider.overrideWithValue(
        connections.FakeBrowserLauncher(),
      ),
    ],
  ),
  _SweepCase(
    name: '14-connections-error',
    location: '/settings/connections',
    signedIn: true,
    overrides: () => <Override>[
      connectionsApiProvider.overrideWithValue(
        connections.FakeConnectionsApi(listFailure: const NetworkFailure()),
      ),
      connectionsCacheProvider.overrideWithValue(
        connections.FakeConnectionsCache(),
      ),
      browserLauncherProvider.overrideWithValue(
        connections.FakeBrowserLauncher(),
      ),
    ],
  ),
  _SweepCase(
    name: '15-action-log-default',
    location: AppRoute.activity.path,
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(
        activity.FakeActivityApi(
          actions: [
            activity.activityAction('action-1'),
            activity.activityAction(
              'action-2',
              status: 'failed',
              category: 'messaging',
              targetService: 'gmail',
              description: 'Send the update email',
            ),
            activity.activityAction('action-3', status: 'proposed'),
          ],
        ),
      ),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '15-action-log-empty',
    location: AppRoute.activity.path,
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(activity.FakeActivityApi()),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '15-action-log-error',
    location: AppRoute.activity.path,
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(
        activity.FakeActivityApi(listFailure: const NetworkFailure()),
      ),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '16-action-detail-default',
    location: '/activity/action-1',
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(
        activity.FakeActivityApi(
          actions: [
            activity.activityAction(
              'action-1',
              description: 'Book the room for Thursday',
              externalReference: 'evt-42',
              costCents: 1200,
            ),
          ],
          approvals: [
            activity.activityApproval(
              'approval-1',
              note: 'Go ahead for Thursday.',
            ),
          ],
        ),
      ),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '16-action-detail-not-reversible',
    location: '/activity/action-1',
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(
        activity.FakeActivityApi(
          actions: [activity.activityAction('action-1', reversible: false)],
        ),
      ),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '16-action-detail-authenticating',
    location: '/activity/action-1',
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(
        activity.FakeActivityApi(
          actions: [
            _purchaseAction(status: 'authenticating', reversible: false),
          ],
        ),
      ),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
      activityBrowserLauncherProvider.overrideWithValue(
        activity.FakeActivityBrowserLauncher(),
      ),
    ],
  ),
  _SweepCase(
    name: '16-action-detail-authentication-abandoned',
    location: '/activity/action-1',
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(
        activity.FakeActivityApi(
          actions: [
            _purchaseAction(
              status: 'failed',
              reversible: false,
              failureReason:
                  'The authentication step was abandoned or expired. '
                  'Nothing was charged.',
            ),
          ],
        ),
      ),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '16-action-detail-failed',
    location: '/activity/action-1',
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(
        activity.FakeActivityApi(
          actions: [
            _purchaseAction(
              status: 'failed',
              reversible: false,
              failureReason: 'Your card was declined. Nothing was charged.',
            ),
          ],
        ),
      ),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
    ],
  ),
  _SweepCase(
    name: '16-action-detail-edited',
    location: '/activity/action-1',
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(
        activity.FakeActivityApi(
          actions: [_purchaseAction(versions: _editedPurchaseVersions())],
        ),
      ),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
    ],
    arrange: _showVersionHistory,
  ),
  _SweepCase(
    name: '16-action-detail-undo-failed',
    location: '/activity/action-1',
    signedIn: true,
    overrides: () => <Override>[
      activityApiProvider.overrideWithValue(
        activity.FakeActivityApi(
          actions: [_purchaseAction()],
          undoFailure: const ConflictFailure(),
        ),
      ),
      activityCacheProvider.overrideWithValue(activity.FakeActivityCache()),
      activityNowProvider.overrideWithValue(_sweepNow),
    ],
    arrange: _rejectRefund,
  ),
  _SweepCase(
    name: '17-memory-default',
    location: '/settings/memory',
    signedIn: true,
    overrides: () => <Override>[
      memoryApiProvider.overrideWithValue(
        memory.FakeMemoryApi(
          memories: [
            memory.shadowMemory('memory-1'),
            memory.shadowMemory(
              'memory-2',
              kind: 'fact',
              content: 'Ravi prefers texts over calls.',
              sourceThreadId: 'thread-1',
            ),
          ],
        ),
      ),
      memoryCacheProvider.overrideWithValue(memory.FakeMemoryCache()),
      memoryLocaleProvider.overrideWithValue('en-US'),
      memoryTimeZoneProvider.overrideWithValue('Etc/UTC'),
    ],
  ),
  _SweepCase(
    name: '17-memory-empty',
    location: '/settings/memory',
    signedIn: true,
    overrides: () => <Override>[
      memoryApiProvider.overrideWithValue(memory.FakeMemoryApi()),
      memoryCacheProvider.overrideWithValue(memory.FakeMemoryCache()),
      memoryLocaleProvider.overrideWithValue('en-US'),
      memoryTimeZoneProvider.overrideWithValue('Etc/UTC'),
    ],
  ),
  _SweepCase(
    name: '17-memory-error',
    location: '/settings/memory',
    signedIn: true,
    overrides: () => <Override>[
      memoryApiProvider.overrideWithValue(
        memory.FakeMemoryApi(listFailure: const NetworkFailure()),
      ),
      memoryCacheProvider.overrideWithValue(memory.FakeMemoryCache()),
      memoryLocaleProvider.overrideWithValue('en-US'),
      memoryTimeZoneProvider.overrideWithValue('Etc/UTC'),
    ],
  ),
  _SweepCase(
    name: '18-settings-default',
    location: '/settings',
    signedIn: true,
    overrides: () => <Override>[
      settingsApiProvider.overrideWithValue(
        settings.FakeSettingsApi(
          notification: settings.settingsPreference(),
          passkeys: [
            settings.settingsPasskey(),
            settings.settingsPasskey(id: 'passkey-2', lastUsedAt: null),
          ],
        ),
      ),
      settingsCacheProvider.overrideWithValue(settings.FakeSettingsCache()),
      settingsTimeZonesProvider.overrideWithValue(const [
        'Etc/UTC',
        'Europe/London',
      ]),
    ],
  ),
  _SweepCase(
    name: '18-settings-device-empty',
    location: '/settings',
    signedIn: true,
    overrides: () => <Override>[
      settingsApiProvider.overrideWithValue(
        settings.FakeSettingsApi(
          notification: settings.settingsPreference(),
          passkeys: const [],
        ),
      ),
      settingsCacheProvider.overrideWithValue(settings.FakeSettingsCache()),
      settingsTimeZonesProvider.overrideWithValue(const [
        'Etc/UTC',
        'Europe/London',
      ]),
    ],
  ),
  _SweepCase(
    name: '18-settings-error',
    location: '/settings',
    signedIn: true,
    overrides: () => <Override>[
      settingsApiProvider.overrideWithValue(
        settings.FakeSettingsApi(readFailure: const NetworkFailure()),
      ),
      settingsCacheProvider.overrideWithValue(settings.FakeSettingsCache()),
      settingsTimeZonesProvider.overrideWithValue(const [
        'Etc/UTC',
        'Europe/London',
      ]),
    ],
  ),
];
