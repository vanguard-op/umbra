import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/features/connections/data/connections_models.dart';
import 'package:umbra/features/connections/presentation/connections_format.dart';
import 'package:umbra/l10n/app_localizations.dart';

/// Screen 14 lives under Settings; the launch-locale copy it renders is part of
/// the Screen 14 purpose (FEAT-006), so the catalog is checked here.
void main() {
  late AppLocalizations l10n;

  setUpAll(() async {
    l10n = await AppLocalizations.delegate.load(const Locale('en'));
  });

  test('the intro names email, calendar, and Stripe payments', () {
    final intro = l10n.connectionsIntro.toLowerCase();

    expect(intro, contains('email'));
    expect(intro, contains('calendar'));
    expect(intro, contains('stripe'));
    expect(intro, contains('payment'));
  });

  test('the Settings path names mail, calendar, and Stripe payments', () {
    final action = l10n.settingsConnectionsAction.toLowerCase();

    expect(action, contains('email'));
    expect(action, contains('calendar'));
    expect(action, contains('stripe'));
    expect(action, contains('payment'));
  });

  test('the empty state names Stripe and the saved payment method', () {
    final body = l10n.connectionsEmptyBody.toLowerCase();

    expect(body, contains('stripe'));
    expect(body, contains('purchase'));
    expect(body, contains('payment method'));
  });

  test('Stripe payment scopes collapse into one Payments line', () {
    final grant = ConnectionView(
      id: 'connection-stripe',
      userId: 'user-1',
      provider: 'stripe',
      scopes: 'stripe.payment_method.read stripe.charge stripe.refund',
      status: 'active',
      connectedAt: DateTime.utc(2026, 12, 1, 9),
    );

    expect(connectionScopeLabels(l10n, grant), [
      l10n.connectionsScopePayments,
      l10n.connectionsScopeRefunds,
    ]);
  });
}
