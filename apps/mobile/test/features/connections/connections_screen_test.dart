import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/features/connections/data/connections_models.dart';
import 'package:umbra/features/connections/presentation/connections_screen.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/connections_fakes.dart';
import 'support/connections_harness.dart';
import 'support/test_fonts.dart';

class _PendingConnectionsApi extends FakeConnectionsApi {
  final _page = Completer<ConnectionPage>();

  @override
  Future<ConnectionPage> listConnections({String? cursor, int limit = 100}) =>
      _page.future;
}

void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    await loadUmbraFonts();
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  testWidgets('each provider card shows its status and scopes', (tester) async {
    await pumpConnections(
      tester,
      api: FakeConnectionsApi(connections: [connectionGrant()]),
    );

    expect(find.text(l10n.connectionsProviderGoogle), findsOneWidget);
    expect(find.text(l10n.connectionsProviderMicrosoft), findsOneWidget);
    expect(find.text(l10n.connectionsStatusActive), findsOneWidget);
    expect(find.text(l10n.connectionsScopeMail), findsOneWidget);
    expect(find.text(l10n.connectionsScopeCalendar), findsOneWidget);
    expect(find.text(l10n.connectionsDisconnect('Google')), findsOneWidget);
    expect(find.text(l10n.connectionsConnect('Microsoft')), findsOneWidget);
  });

  testWidgets('loading shows two provider skeletons', (tester) async {
    await pumpConnections(tester, api: _PendingConnectionsApi(), settle: false);

    expect(find.bySemanticsLabel(l10n.connectionsLoading), findsOneWidget);
    expect(find.text(l10n.connectionsProviderGoogle), findsNothing);
  });

  testWidgets('the header line keeps the Stripe payment purpose on one line', (
    tester,
  ) async {
    await pumpConnections(tester);

    final header = tester.renderObject<RenderParagraph>(
      find.text(l10n.connectionsIntro),
    );
    expect(l10n.connectionsIntro.toLowerCase(), contains('stripe'));
    expect(
      header.didExceedMaxLines,
      isFalse,
      reason: 'the app bar subtitle must not ellipsize Stripe away',
    );
  });

  testWidgets('the empty state offers a Connect action', (tester) async {
    await pumpConnections(tester);

    expect(find.text(l10n.connectionsEmptyHeadline), findsOneWidget);
    expect(find.text(l10n.connectionsConnect('Google')), findsOneWidget);
    expect(find.text(l10n.connectionsConnect('Microsoft')), findsOneWidget);
  });

  testWidgets('a failed read keeps the cached cards with an inline retry', (
    tester,
  ) async {
    final api = FakeConnectionsApi(listFailure: const NetworkFailure());
    await pumpConnections(
      tester,
      api: api,
      cache: FakeConnectionsCache(connections: [connectionGrant()]),
    );

    expect(find.text(l10n.connectionsLoadError), findsOneWidget);
    expect(find.text(l10n.connectionsStatusActive), findsOneWidget);

    final before = api.listCalls;
    await tester.tap(find.text(l10n.retryLabel));
    await tester.pumpAndSettle();
    expect(api.listCalls, greaterThan(before));
  });

  testWidgets('a revoked grant offers Reconnect with the last good time', (
    tester,
  ) async {
    await pumpConnections(
      tester,
      api: FakeConnectionsApi(
        connections: [
          connectionGrant(status: 'revoked', revokedAt: DateTime(2026, 12, 1)),
        ],
      ),
    );

    expect(find.text(l10n.connectionsStatusReconnect), findsOneWidget);
    expect(find.text(l10n.connectionsReconnect('Google')), findsOneWidget);
    expect(find.textContaining('Last connected'), findsOneWidget);
  });

  testWidgets('Connect opens the consent URL and asks for a refresh', (
    tester,
  ) async {
    final launcher = FakeBrowserLauncher();
    final api = FakeConnectionsApi();
    await pumpConnections(tester, api: api, launcher: launcher);

    await tester.tap(find.text(l10n.connectionsConnect('Google')));
    await tester.pumpAndSettle();

    expect(api.authorizeCalls, 1);
    expect(api.lastProvider, 'google');
    expect(launcher.opened, ['https://accounts.example.com/consent']);
    expect(find.text(l10n.connectionsAwaiting('Google')), findsOneWidget);
  });

  testWidgets('a failed authorization request stays inside the card', (
    tester,
  ) async {
    await pumpConnections(
      tester,
      api: FakeConnectionsApi(authorizeFailure: const NetworkFailure()),
    );

    await tester.tap(find.text(l10n.connectionsConnect('Google')));
    await tester.pumpAndSettle();

    expect(find.text(l10n.connectionsConnectError('Google')), findsOneWidget);
    expect(find.text(l10n.connectionsProviderMicrosoft), findsOneWidget);
  });

  testWidgets('a browser that cannot open reports its own failure', (
    tester,
  ) async {
    await pumpConnections(tester, launcher: FakeBrowserLauncher(opens: false));

    await tester.tap(find.text(l10n.connectionsConnect('Google')));
    await tester.pumpAndSettle();

    expect(find.text(l10n.connectionsLaunchError), findsOneWidget);
  });

  testWidgets('Disconnect confirms the actions that stop and then revokes', (
    tester,
  ) async {
    final api = FakeConnectionsApi(connections: [connectionGrant()]);
    await pumpConnections(tester, api: api);

    await tester.tap(find.text(l10n.connectionsDisconnect('Google')));
    await tester.pumpAndSettle();

    expect(
      find.text(l10n.connectionsDisconnectStopBoth('Google')),
      findsOneWidget,
    );
    expect(find.text(l10n.connectionsDisconnectStopNote), findsOneWidget);

    await tester.tap(find.text(l10n.connectionsDisconnectConfirm));
    await tester.pumpAndSettle();

    expect(api.revokeCalls, 1);
    expect(api.lastRevokedId, 'connection-1');
    expect(find.text(l10n.connectionsRevoked('Google')), findsOneWidget);
    expect(find.text(l10n.connectionsReconnect('Google')), findsOneWidget);
  });

  testWidgets('a failed revocation keeps the grant and offers a retry', (
    tester,
  ) async {
    final api = FakeConnectionsApi(
      connections: [connectionGrant()],
      revokeFailure: const NetworkFailure(),
    );
    await pumpConnections(tester, api: api);

    await tester.tap(find.text(l10n.connectionsDisconnect('Google')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.connectionsDisconnectConfirm));
    await tester.pumpAndSettle();

    expect(find.text(l10n.connectionsRevokeError('Google')), findsOneWidget);
    expect(find.text(l10n.connectionsDisconnect('Google')), findsOneWidget);
  });

  testWidgets('offline shows cached grants and disables both writes', (
    tester,
  ) async {
    await pumpConnections(
      tester,
      online: false,
      cache: FakeConnectionsCache(connections: [connectionGrant()]),
    );

    expect(find.text(l10n.connectionsOffline), findsOneWidget);
    expect(
      tester
          .widget<UmbraButton>(
            find.widgetWithText(
              UmbraButton,
              l10n.connectionsDisconnect('Google'),
            ),
          )
          .onPressed,
      isNull,
    );
    expect(
      tester
          .widget<UmbraButton>(
            find.widgetWithText(
              UmbraButton,
              l10n.connectionsConnect('Microsoft'),
            ),
          )
          .onPressed,
      isNull,
    );
  });

  testWidgets('the screen composes at mobile and tablet in both themes', (
    tester,
  ) async {
    for (final entry in <(double, Brightness)>[
      (390, Brightness.light),
      (390, Brightness.dark),
      (834, Brightness.light),
      (834, Brightness.dark),
    ]) {
      await pumpConnections(
        tester,
        api: FakeConnectionsApi(
          connections: [
            connectionGrant(),
            connectionGrant(
              id: 'connection-2',
              provider: 'microsoft',
              scopes: 'https://graph.microsoft.com/Calendars.ReadWrite',
            ),
          ],
        ),
        size: Size(entry.$1, 1180),
        brightness: entry.$2,
      );
      expect(tester.takeException(), isNull);
      expect(find.byType(ConnectionsScreen), findsOneWidget);
      expect(find.text(l10n.connectionsProviderMicrosoft), findsOneWidget);
    }
  });

  testWidgets('the cards survive the largest text scale', (tester) async {
    await pumpConnections(
      tester,
      api: FakeConnectionsApi(
        connections: [
          connectionGrant(),
          connectionGrant(
            id: 'connection-2',
            provider: 'microsoft',
            status: 'revoked',
          ),
        ],
      ),
      textScale: 2,
    );

    expect(tester.takeException(), isNull);
    expect(find.text(l10n.connectionsProviderGoogle), findsOneWidget);
  });
}
