import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/friends/data/friends_models.dart';
import 'package:umbra/features/friends/presentation/friend_requests_screen.dart';
import 'package:umbra/features/friends/presentation/widgets/consent_choice.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/friends_fakes.dart';
import 'support/friends_test_harness.dart';

void main() {
  AppLocalizations l10nFor(WidgetTester tester) =>
      AppLocalizations.of(tester.element(find.byType(FriendRequestsScreen)));

  testWidgets('empty requests point back to friends', (tester) async {
    final rig = FriendsTestRig();
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
        friendsLanding: const Scaffold(body: Text('friends landing')),
      ),
    );
    await tester.pumpAndSettle();

    final l10n = l10nFor(tester);
    expect(find.text(l10n.requestsEmptyTitle), findsOneWidget);
    expect(find.text(l10n.requestsEmptyBody), findsOneWidget);
    expect(find.text(l10n.requestsEmptyAction), findsOneWidget);

    await tester.tap(find.byTooltip(l10n.requestsBack));
    await tester.pumpAndSettle();
    expect(find.text('friends landing'), findsOneWidget);
  });

  testWidgets('one-time consent is selected by default', (tester) async {
    final item = friendshipItem(
      'p1',
      status: 'pending',
      consent: 'one_time',
      name: 'Ravi Menon',
    );
    final rig = FriendsTestRig(api: FakeFriendsApi(pending: [item]));

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
      ),
      size: const Size(390, 1400),
    );
    await tester.pumpAndSettle();

    final l10n = l10nFor(tester);
    expect(find.text(l10n.requestsIncoming('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.requestsIncomingBody), findsOneWidget);
    expect(find.text(l10n.requestsConsentLegend), findsOneWidget);
    expect(find.text(l10n.consentChoiceOneTimeLabel), findsOneWidget);
    expect(
      find.widgetWithText(UmbraButton, l10n.requestsAcceptOneTime),
      findsOneWidget,
    );

    await tester.tap(find.text(l10n.consentChoicePersistentLabel));
    await tester.pumpAndSettle();

    expect(
      find.widgetWithText(UmbraButton, l10n.requestsAcceptPersistent),
      findsOneWidget,
    );
    final accept = find.widgetWithText(
      UmbraButton,
      l10n.requestsAcceptPersistent,
    );
    await tester.tap(accept);
    await tester.pumpAndSettle();

    expect(rig.api.decisions, hasLength(1));
    expect(rig.api.decisions.single.status, 'accepted');
    expect(rig.api.decisions.single.shadowConsent, 'persistent');
    expect(find.text(l10n.requestsEmptyTitle), findsOneWidget);
  });

  testWidgets('declining closes the request without a reason', (tester) async {
    final item = friendshipItem('p1', status: 'pending', name: 'Ravi Menon');
    final rig = FriendsTestRig(api: FakeFriendsApi(pending: [item]));

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
      ),
      size: const Size(390, 1400),
    );
    await tester.pumpAndSettle();

    final l10n = l10nFor(tester);
    final decline = find.widgetWithText(UmbraButton, l10n.requestsDecline);
    await tester.tap(decline);
    await tester.pumpAndSettle();

    expect(rig.api.decisions.single.status, 'declined');
    expect(rig.api.decisions.single.shadowConsent, isNull);
    expect(find.text(l10n.requestsClosed('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.requestsClosedBody), findsOneWidget);
  });

  testWidgets('offline shows the cached request with a disabled accept', (
    tester,
  ) async {
    final item = friendshipItem('p1', status: 'pending', name: 'Ravi Menon');
    final cache = FakeFriendsCache(
      pending: FriendshipPage(items: [item], nextCursor: null),
    );
    final rig = FriendsTestRig(online: false, cache: cache);

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
      ),
    );
    await tester.pumpAndSettle();

    final l10n = l10nFor(tester);
    expect(find.text(l10n.requestsOfflineNotice), findsOneWidget);
    final accept = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.requestsAcceptOneTime),
    );
    expect(accept.onPressed, isNull);
    final decline = tester.widget<UmbraButton>(
      find.widgetWithText(UmbraButton, l10n.requestsDecline),
    );
    expect(decline.onPressed, isNull);
  });

  testWidgets('details sheet explains the consent and closes', (tester) async {
    final item = friendshipItem('p1', status: 'pending', name: 'Ravi Menon');
    final rig = FriendsTestRig(api: FakeFriendsApi(pending: [item]));

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
      ),
    );
    await tester.pumpAndSettle();

    final l10n = l10nFor(tester);
    await tester.tap(find.text(l10n.requestsDetailsTrigger));
    await tester.pumpAndSettle();

    expect(find.text(l10n.consentDetailsTitle), findsOneWidget);
    expect(find.text(l10n.consentDetailsAllowedHeading), findsOneWidget);
    expect(find.text(l10n.consentDetailsLimitsHeading), findsOneWidget);
    expect(find.text(l10n.consentDetailsStopHeading), findsOneWidget);

    await tester.tap(find.text(l10n.consentDetailsClose));
    await tester.pumpAndSettle();
    expect(find.text(l10n.consentDetailsTitle), findsNothing);
  });

  testWidgets('shows a skeleton request card while loading', (tester) async {
    final hold = Completer<void>();
    final rig = FriendsTestRig(api: FakeFriendsApi(hold: hold.future));

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
      ),
    );
    await tester.pump();

    expect(find.byType(UmbraSkeleton), findsWidgets);

    hold.complete();
    await tester.pumpAndSettle();
  });

  testWidgets('a failed read keeps a retry and loads again', (tester) async {
    final api = FakeFriendsApi(pendingError: true);
    final rig = FriendsTestRig(api: api);

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
      ),
    );
    await tester.pumpAndSettle();

    final l10n = l10nFor(tester);
    expect(find.text(l10n.requestsLoadError), findsOneWidget);
    expect(find.text(l10n.requestsEmptyTitle), findsNothing);

    api.pendingError = false;
    api.pending = [friendshipItem('p1', status: 'pending', name: 'Ravi Menon')];
    await tester.tap(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();

    expect(find.text(l10n.requestsIncoming('Ravi Menon')), findsOneWidget);
  });

  testWidgets('outgoing requests wait quietly without a consent choice', (
    tester,
  ) async {
    final item = friendshipItem(
      'p1',
      status: 'pending',
      name: 'Lina Park',
      requesterId: 'user-1',
      addresseeId: 'user-2',
    );
    final rig = FriendsTestRig(api: FakeFriendsApi(pending: [item]));

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
      ),
    );
    await tester.pumpAndSettle();

    final l10n = l10nFor(tester);
    expect(find.text(l10n.requestsOutgoingHeading), findsOneWidget);
    expect(find.text(l10n.requestsOutgoing('Lina Park')), findsOneWidget);
    expect(find.text(l10n.requestsOutgoingBody), findsOneWidget);
    expect(find.text(l10n.requestsOutgoingBadge), findsOneWidget);
    expect(find.byType(ConsentChoice), findsNothing);
  });

  testWidgets('tablet dark layout keeps the consent choice visible', (
    tester,
  ) async {
    final item = friendshipItem('p1', status: 'pending', name: 'Ravi Menon');
    final rig = FriendsTestRig(api: FakeFriendsApi(pending: [item]));

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
        brightness: Brightness.dark,
      ),
      size: friendsTabletSize,
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(
      find.text(l10nFor(tester).requestsIncoming('Ravi Menon')),
      findsOneWidget,
    );
    expect(find.byType(ConsentChoice), findsOneWidget);
    expect(find.byType(ListView), findsOneWidget);
  });

  testWidgets('layout accepts 30 percent text expansion', (tester) async {
    final item = friendshipItem('p1', status: 'pending', name: 'Ravi Menon');
    final rig = FriendsTestRig(api: FakeFriendsApi(pending: [item]));

    tester.platformDispatcher.textScaleFactorTestValue = 1.3;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends/requests',
      ),
    );
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.byType(ConsentChoice), findsOneWidget);
  });
}
