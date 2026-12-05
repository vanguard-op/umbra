import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/features/onboarding/data/onboarding_models.dart';

import '../../core/support/fakes.dart';
import 'support/onboarding_fakes.dart';

void main() {
  testWidgets('Age Attestation starts empty with Continue disabled', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/age');
    await tester.pumpAndSettle();

    expect(find.text('A quick check before you start.'), findsOneWidget);
    final checkbox = tester.widget<Checkbox>(find.byType(Checkbox));
    expect(checkbox.value, isFalse);
    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Confirm and continue'),
    );
    expect(button.onPressed, isNull);
  });

  testWidgets('confirming records the attestation and opens Create Account', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/age');
    await tester.pumpAndSettle();

    await tester.tap(find.byType(Checkbox));
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Confirm and continue'));
    await tester.pumpAndSettle();

    expect(harness.fakeApi.attestCalls, 1);
    expect(harness.currentLocation(tester), '/sign-up');
    expect(find.text('Create your account'), findsOneWidget);
  });

  testWidgets('under age shows the floor with no path forward', (tester) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/age');
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(TextButton, "I'm not 18 yet"));
    await tester.pumpAndSettle();

    expect(find.text('Umbra is for adults.'), findsOneWidget);
    expect(find.byType(Checkbox), findsNothing);
    expect(find.text('Confirm and continue'), findsNothing);

    await tester.tap(find.widgetWithText(FilledButton, 'Back to Welcome'));
    await tester.pumpAndSettle();
    expect(harness.currentLocation(tester), '/welcome');
  });

  testWidgets('a failed attestation shows retry and support', (tester) async {
    final harness = OnboardingHarness();
    harness.fakeApi.ageError = const ApiException(
      ServerFailure(detail: 'The check is unavailable right now.'),
    );
    await harness.pump(tester, '/age');
    await tester.pumpAndSettle();

    await tester.tap(find.byType(Checkbox));
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Confirm and continue'));
    await tester.pumpAndSettle();

    expect(find.text('The check is unavailable right now.'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
    expect(find.text('Contact support'), findsOneWidget);
    expect(harness.currentLocation(tester), '/age');
  });

  testWidgets('the submitting state disables Continue and shows progress', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    harness.fakeApi.ageGate = Completer<AgeAttestation>();
    await harness.pump(tester, '/age');
    await tester.pumpAndSettle();

    await tester.tap(find.byType(Checkbox));
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Confirm and continue'));
    await tester.pump();

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Confirm and continue'),
    );
    expect(button.onPressed, isNull);

    harness.fakeApi.ageGate!.complete(testAttestation);
    await tester.pumpAndSettle();
  });

  testWidgets('a pending account records the attestation and activates', (
    tester,
  ) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(
        user: testUser(ageAttestedAt: null, status: 'pending'),
      ),
    );
    harness.fakeApi.user = testUser();
    await harness.pump(tester, '/age');
    await tester.pumpAndSettle();

    expect(find.text('Finish activating your account.'), findsOneWidget);
    expect(find.text('Confirm my age'), findsOneWidget);

    await tester.tap(find.byType(Checkbox));
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Confirm my age'));
    await tester.pumpAndSettle();

    expect(harness.fakeApi.currentUserCalls, 1);
    expect(harness.fakeSession.updateCalls, 1);
    expect(harness.currentLocation(tester), '/home');
  });

  testWidgets('offline disables the attestation', (tester) async {
    final harness = OnboardingHarness(online: false);
    await harness.pump(tester, '/age');
    await tester.pumpAndSettle();

    expect(
      find.text(
        'Signing in, creating an account, and saving need a connection.',
      ),
      findsOneWidget,
    );
    await tester.tap(find.byType(Checkbox));
    await tester.pump();
    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Confirm and continue'),
    );
    expect(button.onPressed, isNull);
  });
}
