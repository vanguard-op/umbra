import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/onboarding_fakes.dart';

void main() {
  testWidgets('Welcome shows the mark, headline, and both entry actions', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/welcome');
    await tester.pumpAndSettle();

    expect(find.text('Umbra'), findsOneWidget);
    expect(find.text('Your shadow, in the room.'), findsOneWidget);
    expect(find.text('Create account'), findsOneWidget);
    expect(find.text('Sign in'), findsOneWidget);
    expect(
      find.text("Your shadow can't contact anyone until they agree to it."),
      findsOneWidget,
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('Create account opens Age Attestation', (tester) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/welcome');
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();

    expect(harness.currentLocation(tester), '/age');
  });

  testWidgets('Sign in opens the sign-in form', (tester) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/welcome');
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(TextButton, 'Sign in'));
    await tester.pumpAndSettle();

    expect(harness.currentLocation(tester), '/sign-up?mode=sign-in');
  });

  testWidgets('Offline shows the connection notice and disables the actions', (
    tester,
  ) async {
    final harness = OnboardingHarness(online: false);
    await harness.pump(tester, '/welcome');
    await tester.pumpAndSettle();

    expect(
      find.text(
        'Signing in, creating an account, and saving need a connection.',
      ),
      findsOneWidget,
    );
    final create = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Create account'),
    );
    final signIn = tester.widget<TextButton>(
      find.widgetWithText(TextButton, 'Sign in'),
    );
    expect(create.onPressed, isNull);
    expect(signIn.onPressed, isNull);
  });

  testWidgets('an unresolvable return link shows the inline error state', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/welcome?from=https%3A%2F%2Fevil.example');
    await tester.pumpAndSettle();

    expect(find.text("That link didn't lead anywhere."), findsOneWidget);
    expect(find.text('Start again'), findsOneWidget);

    await tester.tap(find.widgetWithText(TextButton, 'Start again'));
    await tester.pumpAndSettle();

    expect(harness.currentLocation(tester), '/welcome');
    expect(find.text("That link didn't lead anywhere."), findsNothing);
  });

  testWidgets('Welcome composes on a tablet without overflow', (tester) async {
    final harness = OnboardingHarness(size: const Size(900, 1200));
    await harness.pump(tester, '/welcome');
    await tester.pumpAndSettle();

    expect(find.text('Your shadow, in the room.'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
