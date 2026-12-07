import 'package:flutter/material.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:umbra/core/connectivity/connectivity_monitor.dart';
import 'package:umbra/core/offline/offline_providers.dart';
import 'package:umbra/core/session/session_providers.dart';
import 'package:umbra/core/session/session_state.dart';
import 'package:umbra/features/activity/data/activity_models.dart';
import 'package:umbra/features/activity/data/activity_providers.dart';
import 'package:umbra/features/activity/presentation/action_detail_screen.dart';
import 'package:umbra/features/activity/presentation/action_log_screen.dart';
import 'package:umbra/features/connections/data/connections_providers.dart';
import 'package:umbra/features/connections/presentation/connections_screen.dart';
import 'package:umbra/features/friends/data/friends_providers.dart';
import 'package:umbra/features/friends/presentation/friend_requests_screen.dart';
import 'package:umbra/features/friends/presentation/friends_screen.dart';
import 'package:umbra/features/friends/presentation/invite_friend_screen.dart';
import 'package:umbra/features/home/data/home_providers.dart';
import 'package:umbra/features/home/presentation/home_screen.dart';
import 'package:umbra/features/memory/data/memory_providers.dart';
import 'package:umbra/features/memory/presentation/shadow_memory_screen.dart';
import 'package:umbra/features/policy/data/policy_providers.dart';
import 'package:umbra/features/policy/presentation/policy_rule_editor_screen.dart';
import 'package:umbra/features/policy/presentation/policy_screen.dart';
import 'package:umbra/features/settings/data/settings_providers.dart';
import 'package:umbra/features/settings/presentation/settings_screen.dart';
import 'package:umbra/features/threads/data/thread_providers.dart';
import 'package:umbra/features/threads/presentation/conversations_screen.dart';
import 'package:umbra/features/threads/presentation/thread_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../core/support/fakes.dart';
import '../features/activity/support/activity_fakes.dart';
import '../features/connections/support/connections_fakes.dart';
import '../features/friends/support/friends_fakes.dart';
import '../features/activity/support/activity_harness.dart';
import '../features/home/support/home_fakes.dart' as home;
import '../features/home/support/home_screen_harness.dart' show homeTestNow;
import '../features/memory/support/memory_fakes.dart';
import '../features/policy/support/policy_fakes.dart';
import '../features/settings/support/settings_fakes.dart';
import '../features/threads/support/thread_fakes.dart' as threads;
import 'support/ios_sweep_harness.dart';

/// Renders the signed-in mobile screens in the iOS-target frame at both
/// declared device classes and both colour modes (NFR-030, Screens 6-18).
void main() {
  setUpAll(loadSweepFonts);

  List<Override> signedIn(List<Override> overrides, {bool online = true}) => [
    ...overrides,
    isOnlineProvider.overrideWithValue(online),
    sessionStateProvider.overrideWithValue(AsyncData(SignedIn(testUser()))),
  ];

  Widget app(
    Widget home, {
    required List<Override> overrides,
    required SweepDevice device,
    required bool dark,
  }) {
    return RepaintBoundary(
      key: sweepCaptureKey,
      child: ProviderScope(
        overrides: overrides,
        child: sweepApp(home, device: device, dark: dark),
      ),
    );
  }

  Future<void> shot(
    WidgetTester tester, {
    required SweepDevice device,
    required bool dark,
    required String name,
    required Widget home,
    required List<Override> overrides,
    Future<void> Function(WidgetTester tester)? arrange,
  }) async {
    await runSweep(tester, device, () async {
      await tester.pumpWidget(
        app(home, overrides: overrides, device: device, dark: dark),
      );
      await pumpSweepFrames(tester, 14);
      if (arrange != null) {
        await arrange(tester);
        await pumpSweepFrames(tester, 8);
      }
      expect(tester.takeException(), isNull);
      await captureSweep(tester, name, device: device, dark: dark);
    });
  }

  /// A purchase fixture for Screen 16's Stripe states.
  ActivityAction purchaseAction({
    String id = 'action-1',
    String status = 'executed',
    bool reversible = true,
    int costCents = 1299,
    List<ActionVersion>? versions,
    String? failureReason,
  }) {
    return activityAction(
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
  List<ActionVersion> editedPurchaseVersions() {
    final proposedAt = DateTime.utc(2026, 12, 5, 9);
    final approvedAt = DateTime.utc(2026, 12, 5, 10);
    return [
      activityVersion(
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
      activityVersion(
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
  Future<void> showVersionHistory(WidgetTester tester) async {
    final l10n = AppLocalizations.of(
      tester.element(find.byType(ActionDetailScreen)),
    );
    await tester.ensureVisible(find.text(l10n.actionDetailVersionsHeading));
    await tester.drag(find.byType(Scrollable).first, const Offset(0, -280));
  }

  /// A refused refund: the action stays executed and the recovery note shows.
  Future<void> rejectRefund(WidgetTester tester) async {
    final l10n = AppLocalizations.of(
      tester.element(find.byType(ActionDetailScreen)),
    );
    await tester.ensureVisible(find.text(l10n.actionDetailRefundAction));
    await tester.tap(find.text(l10n.actionDetailRefundAction));
    await pumpSweepFrames(tester, 6);
    await tester.tap(
      find.widgetWithText(TextButton, l10n.actionDetailRefundConfirm),
    );
    await pumpSweepFrames(tester, 14);
  }

  for (final device in SweepDevice.values) {
    for (final dark in [false, true]) {
      final mode = dark ? 'dark' : 'light';

      testWidgets('${device.label}/$mode: Screen 6 Home', (tester) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '06-home-default',
          home: const HomeScreen(),
          overrides: signedIn([
            homeApiProvider.overrideWithValue(
              home.FakeHomeApi(
                threads: [home.threadItem('thread-1', name: 'Ravi Menon')],
                approvals: [home.approvalItem('approval-1')],
                actions: [home.homeAction('action-1')],
                digestHour: 9,
              ),
            ),
            homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
            homeNowProvider.overrideWithValue(homeTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 6 Home empty', (tester) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '06-home-empty',
          home: const HomeScreen(),
          overrides: signedIn([
            homeApiProvider.overrideWithValue(home.FakeHomeApi()),
            homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
            homeNowProvider.overrideWithValue(homeTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 7 Conversations', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '07-conversations-default',
          home: const ConversationsScreen(),
          overrides: signedIn([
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
            homeNowProvider.overrideWithValue(homeTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 7 Conversations empty', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '07-conversations-empty',
          home: const ConversationsScreen(),
          overrides: signedIn([
            homeApiProvider.overrideWithValue(home.FakeHomeApi()),
            homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
            homeNowProvider.overrideWithValue(homeTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 8 Thread', (tester) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '08-thread-default',
          home: const ThreadScreen(threadId: 'thread-1'),
          overrides: signedIn([
            threadApiProvider.overrideWithValue(
              threads.FakeThreadApi(
                messages: [threads.threadItem()],
                approval: threads.threadApproval(),
              ),
            ),
            threadCacheProvider.overrideWithValue(threads.FakeThreadCache()),
            threadNowProvider.overrideWithValue(threads.threadTestNow),
            outboxStoreProvider.overrideWithValue(threads.MemoryOutboxStore()),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 8 Thread held', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '08-thread-held-self-harm',
          home: const ThreadScreen(threadId: 'thread-1'),
          overrides: signedIn([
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
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 9 Friends', (tester) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '09-friends-default',
          home: const FriendsScreen(),
          overrides: signedIn([
            friendsApiProvider.overrideWithValue(
              FakeFriendsApi(
                accepted: [
                  friendshipItem(
                    'friendship-1',
                    status: 'accepted',
                    consent: 'persistent',
                    name: 'Ravi Menon',
                  ),
                  friendshipItem(
                    'friendship-2',
                    status: 'accepted',
                    consent: 'none',
                    name: 'Lina Park',
                    counterpartId: 'user-3',
                  ),
                ],
                pending: [friendshipItem('friendship-3')],
                groups: [friendGroup('group-1')],
              ),
            ),
            friendsCacheProvider.overrideWithValue(FakeFriendsCache()),
            friendsNowProvider.overrideWithValue(friendsTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 9 Friends empty', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '09-friends-empty',
          home: const FriendsScreen(),
          overrides: signedIn([
            friendsApiProvider.overrideWithValue(FakeFriendsApi()),
            friendsCacheProvider.overrideWithValue(FakeFriendsCache()),
            friendsNowProvider.overrideWithValue(friendsTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 10 Friend requests', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '10-friend-requests-default',
          home: const FriendRequestsScreen(),
          overrides: signedIn([
            friendsApiProvider.overrideWithValue(
              FakeFriendsApi(
                pending: [
                  friendshipItem('friendship-1'),
                  friendshipItem(
                    'friendship-2',
                    name: 'Lina Park',
                    counterpartId: 'user-3',
                  ),
                ],
              ),
            ),
            friendsCacheProvider.overrideWithValue(FakeFriendsCache()),
            friendsNowProvider.overrideWithValue(friendsTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 11 Invite friend', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '11-invite-default',
          home: const InviteFriendScreen(),
          overrides: signedIn([
            friendsApiProvider.overrideWithValue(
              FakeFriendsApi(
                invites: [
                  inviteEntity('invite-1', email: 'friend@example.com'),
                ],
              ),
            ),
            friendsCacheProvider.overrideWithValue(FakeFriendsCache()),
            friendsNowProvider.overrideWithValue(friendsTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 12 Policy', (tester) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '12-policy-default',
          home: const PolicyScreen(),
          overrides: signedIn([
            policyApiProvider.overrideWithValue(
              FakePolicyApi(
                rules: [
                  policyRule('rule-1', decision: 'ask'),
                  policyRule(
                    'rule-2',
                    actionCategory: 'purchases',
                    spendLimitCents: 5000,
                  ),
                ],
                scopes: policyScopes(
                  friendships: {'user-2': 'Ravi Menon'},
                  groups: {'group-1': 'Close friends'},
                ),
              ),
            ),
            policyCacheProvider.overrideWithValue(FakePolicyCache()),
            policyLocaleProvider.overrideWithValue('en-US'),
            policyTimeZoneProvider.overrideWithValue('Etc/UTC'),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 12 Policy empty', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '12-policy-empty',
          home: const PolicyScreen(),
          overrides: signedIn([
            policyApiProvider.overrideWithValue(FakePolicyApi()),
            policyCacheProvider.overrideWithValue(FakePolicyCache()),
            policyLocaleProvider.overrideWithValue('en-US'),
            policyTimeZoneProvider.overrideWithValue('Etc/UTC'),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 13 Rule editor', (
        tester,
      ) async {
        await runSweep(tester, device, () async {
          final router = GoRouter(
            initialLocation: '/settings/policy/rule-1',
            routes: [
              GoRoute(
                path: '/settings/policy',
                builder: (context, state) =>
                    const Scaffold(body: Text('Policy')),
                routes: [
                  GoRoute(
                    path: ':ruleId',
                    builder: (context, state) => PolicyRuleEditorScreen(
                      ruleId: state.pathParameters['ruleId'] ?? '',
                    ),
                  ),
                ],
              ),
            ],
          );
          addTearDown(router.dispose);
          await tester.pumpWidget(
            RepaintBoundary(
              key: sweepCaptureKey,
              child: ProviderScope(
                overrides: signedIn([
                  policyApiProvider.overrideWithValue(
                    FakePolicyApi(
                      rules: [
                        policyRule(
                          'rule-1',
                          actionCategory: 'purchases',
                          decision: 'ask',
                          spendLimitCents: 5000,
                          quietStart: '22:00',
                          quietEnd: '07:00',
                        ),
                      ],
                      scopes: policyScopes(
                        friendships: {'user-2': 'Ravi Menon'},
                      ),
                    ),
                  ),
                  policyCacheProvider.overrideWithValue(FakePolicyCache()),
                  policyLocaleProvider.overrideWithValue('en-US'),
                  policyTimeZoneProvider.overrideWithValue('Etc/UTC'),
                ]),
                child: sweepRouterApp(router, device: device, dark: dark),
              ),
            ),
          );
          await pumpSweepFrames(tester, 14);
          expect(tester.takeException(), isNull);
          await captureSweep(
            tester,
            '13-rule-editor-default',
            device: device,
            dark: dark,
          );
        });
      });

      testWidgets('${device.label}/$mode: Screen 14 Connections', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '14-connections-default',
          home: const ConnectionsScreen(),
          overrides: signedIn([
            connectionsApiProvider.overrideWithValue(
              FakeConnectionsApi(
                connections: [
                  connectionGrant(),
                  connectionGrant(
                    id: 'connection-2',
                    provider: 'stripe',
                    scopes: 'payment_method purchases refunds',
                  ),
                ],
              ),
            ),
            connectionsCacheProvider.overrideWithValue(FakeConnectionsCache()),
            browserLauncherProvider.overrideWithValue(FakeBrowserLauncher()),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 14 Connections empty', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '14-connections-empty',
          home: const ConnectionsScreen(),
          overrides: signedIn([
            connectionsApiProvider.overrideWithValue(FakeConnectionsApi()),
            connectionsCacheProvider.overrideWithValue(FakeConnectionsCache()),
            browserLauncherProvider.overrideWithValue(FakeBrowserLauncher()),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 15 Action log', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '15-action-log-default',
          home: const ActionLogScreen(),
          overrides: signedIn([
            activityApiProvider.overrideWithValue(
              FakeActivityApi(
                actions: [
                  activityAction('action-1'),
                  activityAction(
                    'action-2',
                    status: 'failed',
                    category: 'messaging',
                    targetService: 'gmail',
                    description: 'Send the update email',
                  ),
                  activityAction('action-3', status: 'proposed'),
                ],
              ),
            ),
            activityCacheProvider.overrideWithValue(FakeActivityCache()),
            activityNowProvider.overrideWithValue(activityTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 15 Action log empty', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '15-action-log-empty',
          home: const ActionLogScreen(),
          overrides: signedIn([
            activityApiProvider.overrideWithValue(FakeActivityApi()),
            activityCacheProvider.overrideWithValue(FakeActivityCache()),
            activityNowProvider.overrideWithValue(activityTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 16 Action detail', (
        tester,
      ) async {
        final action = activityAction(
          'action-1',
          description: 'Book the room for Thursday',
          externalReference: 'evt-42',
          costCents: 1200,
        );
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '16-action-detail-default',
          home: const ActionDetailScreen(actionId: 'action-1'),
          overrides: signedIn([
            activityApiProvider.overrideWithValue(
              FakeActivityApi(
                actions: [action],
                approvals: [
                  activityApproval(
                    'approval-1',
                    note: 'Go ahead for Thursday.',
                  ),
                ],
              ),
            ),
            activityCacheProvider.overrideWithValue(FakeActivityCache()),
            activityNowProvider.overrideWithValue(activityTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 16 Action not reversible', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '16-action-detail-not-reversible',
          home: const ActionDetailScreen(actionId: 'action-1'),
          overrides: signedIn([
            activityApiProvider.overrideWithValue(
              FakeActivityApi(
                actions: [activityAction('action-1', reversible: false)],
              ),
            ),
            activityCacheProvider.overrideWithValue(FakeActivityCache()),
            activityNowProvider.overrideWithValue(activityTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 16 Action authenticating', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '16-action-detail-authenticating',
          home: const ActionDetailScreen(actionId: 'action-1'),
          overrides: signedIn([
            activityApiProvider.overrideWithValue(
              FakeActivityApi(
                actions: [
                  purchaseAction(status: 'authenticating', reversible: false),
                ],
              ),
            ),
            activityCacheProvider.overrideWithValue(FakeActivityCache()),
            activityNowProvider.overrideWithValue(activityTestNow),
            activityBrowserLauncherProvider.overrideWithValue(
              FakeActivityBrowserLauncher(),
            ),
          ]),
        );
      });

      testWidgets(
        '${device.label}/$mode: Screen 16 Action authentication abandoned',
        (tester) async {
          await shot(
            tester,
            device: device,
            dark: dark,
            name: '16-action-detail-authentication-abandoned',
            home: const ActionDetailScreen(actionId: 'action-1'),
            overrides: signedIn([
              activityApiProvider.overrideWithValue(
                FakeActivityApi(
                  actions: [
                    purchaseAction(
                      status: 'failed',
                      reversible: false,
                      failureReason:
                          'The authentication step was abandoned or expired. '
                          'Nothing was charged.',
                    ),
                  ],
                ),
              ),
              activityCacheProvider.overrideWithValue(FakeActivityCache()),
              activityNowProvider.overrideWithValue(activityTestNow),
            ]),
          );
        },
      );

      testWidgets('${device.label}/$mode: Screen 16 Action failed', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '16-action-detail-failed',
          home: const ActionDetailScreen(actionId: 'action-1'),
          overrides: signedIn([
            activityApiProvider.overrideWithValue(
              FakeActivityApi(
                actions: [
                  purchaseAction(
                    status: 'failed',
                    reversible: false,
                    failureReason:
                        'Your card was declined. Nothing was charged.',
                  ),
                ],
              ),
            ),
            activityCacheProvider.overrideWithValue(FakeActivityCache()),
            activityNowProvider.overrideWithValue(activityTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 16 Action edited', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '16-action-detail-edited',
          home: const ActionDetailScreen(actionId: 'action-1'),
          overrides: signedIn([
            activityApiProvider.overrideWithValue(
              FakeActivityApi(
                actions: [purchaseAction(versions: editedPurchaseVersions())],
              ),
            ),
            activityCacheProvider.overrideWithValue(FakeActivityCache()),
            activityNowProvider.overrideWithValue(activityTestNow),
          ]),
          arrange: showVersionHistory,
        );
      });

      testWidgets('${device.label}/$mode: Screen 16 Action undo failed', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '16-action-detail-undo-failed',
          home: const ActionDetailScreen(actionId: 'action-1'),
          overrides: signedIn([
            activityApiProvider.overrideWithValue(
              FakeActivityApi(
                actions: [purchaseAction()],
                undoFailure: const ConflictFailure(),
              ),
            ),
            activityCacheProvider.overrideWithValue(FakeActivityCache()),
            activityNowProvider.overrideWithValue(activityTestNow),
          ]),
          arrange: rejectRefund,
        );
      });

      testWidgets('${device.label}/$mode: Screen 17 Shadow memory', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '17-memory-default',
          home: const ShadowMemoryScreen(),
          overrides: signedIn([
            memoryApiProvider.overrideWithValue(
              FakeMemoryApi(
                memories: [
                  shadowMemory('memory-1'),
                  shadowMemory(
                    'memory-2',
                    kind: 'fact',
                    content: 'Ravi prefers texts over calls.',
                    sourceThreadId: 'thread-1',
                  ),
                ],
              ),
            ),
            memoryCacheProvider.overrideWithValue(FakeMemoryCache()),
            memoryLocaleProvider.overrideWithValue('en-US'),
            memoryTimeZoneProvider.overrideWithValue('Etc/UTC'),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 17 Shadow memory empty', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '17-memory-empty',
          home: const ShadowMemoryScreen(),
          overrides: signedIn([
            memoryApiProvider.overrideWithValue(FakeMemoryApi()),
            memoryCacheProvider.overrideWithValue(FakeMemoryCache()),
            memoryLocaleProvider.overrideWithValue('en-US'),
            memoryTimeZoneProvider.overrideWithValue('Etc/UTC'),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 18 Settings', (tester) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '18-settings-default',
          home: const SettingsScreen(),
          overrides: signedIn([
            settingsApiProvider.overrideWithValue(
              FakeSettingsApi(
                notification: settingsPreference(),
                passkeys: [
                  settingsPasskey(),
                  settingsPasskey(id: 'passkey-2', lastUsedAt: null),
                ],
              ),
            ),
            settingsCacheProvider.overrideWithValue(FakeSettingsCache()),
            settingsTimeZonesProvider.overrideWithValue(const [
              'Etc/UTC',
              'Europe/London',
            ]),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 18 Settings no device', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '18-settings-device-empty',
          home: const SettingsScreen(),
          overrides: signedIn([
            settingsApiProvider.overrideWithValue(
              FakeSettingsApi(
                notification: settingsPreference(),
                passkeys: const [],
              ),
            ),
            settingsCacheProvider.overrideWithValue(FakeSettingsCache()),
            settingsTimeZonesProvider.overrideWithValue(const [
              'Etc/UTC',
              'Europe/London',
            ]),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 6 Home error', (tester) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '06-home-error',
          home: const HomeScreen(),
          overrides: signedIn([
            homeApiProvider.overrideWithValue(
              home.FakeHomeApi(approvalsError: true, threadsError: true),
            ),
            homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
            homeNowProvider.overrideWithValue(homeTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 7 Conversations error', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '07-conversations-error',
          home: const ConversationsScreen(),
          overrides: signedIn([
            homeApiProvider.overrideWithValue(
              home.FakeHomeApi(threadsError: true),
            ),
            homeCacheProvider.overrideWithValue(home.FakeHomeCache()),
            homeNowProvider.overrideWithValue(homeTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 8 Thread error', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '08-thread-error',
          home: const ThreadScreen(threadId: 'thread-1'),
          overrides: signedIn([
            threadApiProvider.overrideWithValue(
              threads.FakeThreadApi(detailError: const NetworkFailure()),
            ),
            threadCacheProvider.overrideWithValue(threads.FakeThreadCache()),
            threadNowProvider.overrideWithValue(threads.threadTestNow),
            outboxStoreProvider.overrideWithValue(threads.MemoryOutboxStore()),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 9 Friends error', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '09-friends-error',
          home: const FriendsScreen(),
          overrides: signedIn([
            friendsApiProvider.overrideWithValue(
              FakeFriendsApi(acceptedError: true),
            ),
            friendsCacheProvider.overrideWithValue(FakeFriendsCache()),
            friendsNowProvider.overrideWithValue(friendsTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 12 Policy error', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '12-policy-error',
          home: const PolicyScreen(),
          overrides: signedIn([
            policyApiProvider.overrideWithValue(
              FakePolicyApi(listFailure: const NetworkFailure()),
            ),
            policyCacheProvider.overrideWithValue(FakePolicyCache()),
            policyLocaleProvider.overrideWithValue('en-US'),
            policyTimeZoneProvider.overrideWithValue('Etc/UTC'),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 14 Connections error', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '14-connections-error',
          home: const ConnectionsScreen(),
          overrides: signedIn([
            connectionsApiProvider.overrideWithValue(
              FakeConnectionsApi(listFailure: const NetworkFailure()),
            ),
            connectionsCacheProvider.overrideWithValue(FakeConnectionsCache()),
            browserLauncherProvider.overrideWithValue(FakeBrowserLauncher()),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 15 Action log error', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '15-action-log-error',
          home: const ActionLogScreen(),
          overrides: signedIn([
            activityApiProvider.overrideWithValue(
              FakeActivityApi(listFailure: const NetworkFailure()),
            ),
            activityCacheProvider.overrideWithValue(FakeActivityCache()),
            activityNowProvider.overrideWithValue(activityTestNow),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 17 Memory error', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '17-memory-error',
          home: const ShadowMemoryScreen(),
          overrides: signedIn([
            memoryApiProvider.overrideWithValue(
              FakeMemoryApi(listFailure: const NetworkFailure()),
            ),
            memoryCacheProvider.overrideWithValue(FakeMemoryCache()),
            memoryLocaleProvider.overrideWithValue('en-US'),
            memoryTimeZoneProvider.overrideWithValue('Etc/UTC'),
          ]),
        );
      });

      testWidgets('${device.label}/$mode: Screen 18 Settings error', (
        tester,
      ) async {
        await shot(
          tester,
          device: device,
          dark: dark,
          name: '18-settings-error',
          home: const SettingsScreen(),
          overrides: signedIn([
            settingsApiProvider.overrideWithValue(
              FakeSettingsApi(readFailure: const NetworkFailure()),
            ),
            settingsCacheProvider.overrideWithValue(FakeSettingsCache()),
            settingsTimeZonesProvider.overrideWithValue(const [
              'Etc/UTC',
              'Europe/London',
            ]),
          ]),
        );
      });
    }
  }
}
