import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/telemetry/telemetry_client.dart';
import 'package:umbra/core/telemetry/telemetry_event.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/friends/data/friends_models.dart';
import 'package:umbra/features/friends/presentation/friends_screen.dart';
import 'package:umbra/features/friends/presentation/widgets/friend_consent_sheet.dart';
import 'package:umbra/l10n/app_localizations.dart';

import '../../core/support/fakes.dart';
import 'support/friends_fakes.dart';
import 'support/friends_test_harness.dart';

class _FakeTelemetryIdentityStore extends TelemetryIdentityStore {
  @override
  Future<TelemetryIdentity> load() async => const TelemetryIdentity(
    anonymousId: 'anonymous-test',
    sessionId: 'session-test',
    platform: 'test',
    appVersion: '0.1.0',
    locale: 'en-US',
  );
}

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  Future<void> pumpFriends(
    WidgetTester tester, {
    required FakeFriendsApi api,
    FakeFriendsCache? cache,
    TelemetryClient? telemetry,
    bool online = true,
    Size size = friendsMobileSize,
  }) async {
    final rig = FriendsTestRig(
      api: api,
      cache: cache,
      telemetry: telemetry,
      online: online,
    );
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
      size: size,
    );
    await tester.pumpAndSettle();
  }

  Future<void> openMenu(WidgetTester tester, String name) async {
    await tester.tap(find.byTooltip(l10n.friendsBlockMenuLabel(name)));
    await tester.pumpAndSettle();
  }

  testWidgets('changing consent saves the scope and updates the badge', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [
        friendshipItem(
          'f1',
          status: 'accepted',
          consent: 'persistent',
          name: 'Ravi Menon',
        ),
      ],
    );
    await pumpFriends(tester, api: api);

    await openMenu(tester, 'Ravi Menon');
    await tester.tap(find.text(l10n.friendsChangeConsent));
    await tester.pumpAndSettle();

    expect(find.text(l10n.friendsConsentTitle('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.friendsConsentSubtitle), findsOneWidget);

    await tester.tap(
      find.descendant(
        of: find.byType(FriendConsentSheet),
        matching: find.text(l10n.consentChoiceNoneLabel),
      ),
    );
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(l10n.friendsConsentSave));
    await tester.tap(find.text(l10n.friendsConsentSave));
    await tester.pumpAndSettle();

    expect(api.consentCalls, 1);
    expect(api.lastConsentScope, 'none');
    expect(find.text(l10n.friendsConsentSaved('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.consentBadgeNone), findsOneWidget);
    expect(find.text(l10n.consentBadgePersistent), findsNothing);
  });

  testWidgets('the consent change stays open with an inline error when it '
      'fails', (tester) async {
    final api = FakeFriendsApi(
      accepted: [
        friendshipItem('f1', status: 'accepted', consent: 'persistent'),
      ],
      consentError: true,
    );
    await pumpFriends(tester, api: api);

    await openMenu(tester, 'Ravi Menon');
    await tester.tap(find.text(l10n.friendsChangeConsent));
    await tester.pumpAndSettle();
    await tester.tap(
      find.descendant(
        of: find.byType(FriendConsentSheet),
        matching: find.text(l10n.consentChoiceOneTimeLabel),
      ),
    );
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(l10n.friendsConsentSave));
    await tester.tap(find.text(l10n.friendsConsentSave));
    await tester.pumpAndSettle();

    expect(find.text(l10n.friendsConsentError), findsOneWidget);
    expect(find.byType(FriendConsentSheet), findsOneWidget);
    expect(find.text(l10n.consentBadgePersistent), findsOneWidget);
  });

  testWidgets('offline consent changes queue and disclose that they have not '
      'applied', (tester) async {
    final item = friendshipItem(
      'f1',
      status: 'accepted',
      consent: 'persistent',
    );
    final cache = FakeFriendsCache(
      accepted: FriendshipPage(items: [item], nextCursor: null),
    );
    final outbox = FriendsMemoryOutboxStore();
    final rig = FriendsTestRig(
      api: FakeFriendsApi(),
      cache: cache,
      online: false,
      outbox: outbox,
    );
    await pumpFriendsApp(
      tester,
      buildFriendsApp(
        overrides: rig.overrides,
        initialLocation: '/friends',
        friendsLanding: const FriendsScreen(),
      ),
      size: friendsMobileSize,
    );
    await tester.pumpAndSettle();

    await openMenu(tester, 'Ravi Menon');
    await tester.tap(find.text(l10n.friendsChangeConsent));
    await tester.pumpAndSettle();
    await tester.tap(
      find.descendant(
        of: find.byType(FriendConsentSheet),
        matching: find.text(l10n.consentChoiceNoneLabel),
      ),
    );
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(l10n.friendsConsentSave));
    await tester.tap(find.text(l10n.friendsConsentSave));
    await tester.pumpAndSettle();

    expect(outbox.entries, hasLength(1));
    expect(outbox.entries.single.method, 'PATCH');
    expect(outbox.entries.single.path, '/v1/friendships/f1');
    expect(jsonDecode(outbox.entries.single.body!), {'shadowConsent': 'none'});
    expect(find.text(l10n.friendsConsentQueued), findsOneWidget);
  });

  testWidgets('change consent is offered only to the owner who granted it', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [
        friendshipItem(
          'f1',
          requesterId: 'user-1',
          addresseeId: 'user-2',
          status: 'accepted',
          consent: 'persistent',
        ),
      ],
    );
    await pumpFriends(tester, api: api);

    await openMenu(tester, 'Ravi Menon');

    expect(find.text(l10n.friendsChangeConsent), findsNothing);
    expect(find.text(l10n.friendsRemove), findsOneWidget);
  });

  testWidgets('a blocked friend must be unblocked before Remove friend is '
      'offered', (tester) async {
    final api = FakeFriendsApi(
      blocked: [
        friendshipItem(
          'f1',
          status: 'blocked',
          consent: 'none',
          name: 'Ravi Menon',
        ),
      ],
      blocks: [friendBlock()],
    );
    await pumpFriends(tester, api: api);

    await openMenu(tester, 'Ravi Menon');

    expect(find.text(l10n.friendsUnblock), findsWidgets);
    expect(find.text(l10n.friendsRemove), findsNothing);
    expect(find.text(l10n.friendsChangeConsent), findsNothing);
  });

  testWidgets('removing a friend confirms the consequence, calls DELETE, '
      'removes the row, and emits EVT-037', (tester) async {
    final sink = RecordingTelemetrySink();
    final telemetry = TelemetryClient(
      identityStore: _FakeTelemetryIdentityStore(),
      sink: sink,
    );
    await telemetry.initialize();
    telemetry.setConsent(true);
    final api = FakeFriendsApi(
      accepted: [
        friendshipItem(
          'f1',
          status: 'accepted',
          consent: 'persistent',
          name: 'Ravi Menon',
        ),
      ],
    );
    await pumpFriends(tester, api: api, telemetry: telemetry);

    await openMenu(tester, 'Ravi Menon');
    await tester.tap(find.text(l10n.friendsRemove));
    await tester.pumpAndSettle();

    expect(find.text(l10n.friendsRemoveTitle('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.friendsRemoveBody), findsOneWidget);

    await tester.tap(find.text(l10n.friendsRemoveConfirm));
    await tester.pumpAndSettle();

    expect(api.removeCalls, 1);
    expect(api.lastRemovedFriendshipId, 'f1');
    expect(find.text('Ravi Menon'), findsNothing);
    expect(find.text(l10n.friendsRemoved('Ravi Menon')), findsOneWidget);
    expect(sink.payloads.single['event'], TelemetryEvents.friendshipRevoked);
  });

  testWidgets('a failed removal keeps the dialog open and the friendship '
      'unchanged', (tester) async {
    final api = FakeFriendsApi(
      accepted: [
        friendshipItem('f1', status: 'accepted', consent: 'persistent'),
      ],
      removeError: true,
    );
    await pumpFriends(tester, api: api);

    await openMenu(tester, 'Ravi Menon');
    await tester.tap(find.text(l10n.friendsRemove));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.friendsRemoveConfirm));
    await tester.pumpAndSettle();

    expect(find.text(l10n.friendsRemoveTitle('Ravi Menon')), findsOneWidget);
    expect(find.text(l10n.friendsRemoveError), findsOneWidget);
    expect(find.text('Ravi Menon'), findsWidgets);
    expect(find.text(l10n.consentBadgePersistent), findsOneWidget);
  });

  testWidgets('the consent sheet composes at tablet width without overflow', (
    tester,
  ) async {
    final api = FakeFriendsApi(
      accepted: [
        friendshipItem(
          'f1',
          status: 'accepted',
          consent: 'persistent',
          name: 'Ravi Menon',
        ),
      ],
    );
    await pumpFriends(tester, api: api, size: friendsTabletSize);

    await openMenu(tester, 'Ravi Menon');
    await tester.tap(find.text(l10n.friendsChangeConsent));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.byType(UmbraButton), findsWidgets);
  });
}
