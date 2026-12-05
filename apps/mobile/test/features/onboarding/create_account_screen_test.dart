import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/features/onboarding/controllers/onboarding_draft_controller.dart';

import '../../core/support/fakes.dart';
import 'support/onboarding_fakes.dart';

void main() {
  Future<void> pumpCreate(
    WidgetTester tester,
    OnboardingHarness harness, {
    bool withAttestation = true,
    String location = '/sign-up',
  }) async {
    final container = await harness.pump(tester, location);
    if (withAttestation) {
      container
          .read(onboardingDraftProvider.notifier)
          .setAttestationToken('attestation-1');
    }
    await tester.pump();
  }

  testWidgets('Create Account starts empty and needs the age attestation', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await pumpCreate(tester, harness, withAttestation: false);
    await tester.pumpAndSettle();

    expect(find.text('Create your account'), findsOneWidget);
    expect(
      find.text('Confirm your age before creating an account.'),
      findsOneWidget,
    );
    expect(find.text('Confirm my age'), findsOneWidget);
    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Create account'),
    );
    expect(button.onPressed, isNull);

    await tester.tap(find.widgetWithText(TextButton, 'Confirm my age'));
    await tester.pumpAndSettle();
    expect(harness.currentLocation(tester), '/age');
  });

  testWidgets('a valid email creates the passkey account and opens Profile', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await pumpCreate(tester, harness);
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'ama@example.com');
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();

    expect(harness.fakePasskeys.createCalls, 1);
    expect(harness.fakeApi.registrationOptionsCalls, 1);
    expect(harness.fakeApi.registerCalls, 1);
    expect(harness.fakeApi.lastEmail, 'ama@example.com');
    expect(harness.fakeApi.lastAttestationToken, 'attestation-1');
    expect(harness.fakeSession.signedIn, hasLength(1));
    expect(harness.currentLocation(tester), '/onboarding/profile');
  });

  testWidgets('an invalid email marks the field and disables Create', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await pumpCreate(tester, harness);
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'not-an-email');
    await tester.pump();

    expect(find.text('Enter a valid email address.'), findsOneWidget);
    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Create account'),
    );
    expect(button.onPressed, isNull);
  });

  testWidgets('a duplicate email keeps the address and switches to sign-in', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    harness.fakeApi.registerError = const ApiException(
      ConflictFailure(detail: 'That email already belongs to an account.'),
    );
    await pumpCreate(tester, harness);
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'ama@example.com');
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pumpAndSettle();

    expect(
      find.text('That email already has an account. Sign in instead.'),
      findsOneWidget,
    );
    expect(find.text('Welcome back'), findsOneWidget);
    expect(
      tester.widget<TextField>(find.byType(TextField).first).controller!.text,
      'ama@example.com',
    );
    expect(find.widgetWithText(FilledButton, 'Sign in'), findsOneWidget);
  });

  testWidgets('an unavailable passkey falls back to a one-time email code', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    harness.fakePasskeys.unavailable = true;
    await pumpCreate(tester, harness);
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'ama@example.com');
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await pumpFrames(tester);

    expect(harness.fakeApi.sendCodeCalls, 1);
    expect(harness.fakeApi.lastCodePurpose, 'registration');
    expect(
      find.text(
        "Passkeys aren't available on this device. We'll use an email code instead.",
      ),
      findsOneWidget,
    );
    expect(find.text('One-time code'), findsOneWidget);
    expect(find.text('We sent a code to ama@example.com.'), findsOneWidget);

    await tester.enterText(find.byType(TextField).last, '123456');
    await tester.pump();
    await tester.ensureVisible(
      find.widgetWithText(FilledButton, 'Use this code'),
    );
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Use this code'));
    await pumpFrames(tester);

    expect(harness.fakeApi.emailCodeSessionCalls, 1);
    expect(harness.fakeApi.lastCode, '123456');
    expect(harness.currentLocation(tester), '/onboarding/profile');
  });

  testWidgets('the email code link replaces the passkey prompt', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await pumpCreate(tester, harness);
    await tester.pumpAndSettle();

    await tester.tap(
      find.widgetWithText(TextButton, 'Use an email code instead'),
    );
    await tester.pumpAndSettle();

    expect(
      find.text("We'll email you a one-time code to use instead of a passkey."),
      findsOneWidget,
    );
    expect(
      find.widgetWithText(FilledButton, 'Email me a code'),
      findsOneWidget,
    );
  });

  testWidgets('sign-in mode exchanges a passkey assertion for a session', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/sign-up?mode=sign-in');
    await tester.pumpAndSettle();

    expect(find.text('Welcome back'), findsOneWidget);
    await tester.enterText(find.byType(TextField).first, 'ama@example.com');
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();

    expect(harness.fakeApi.signInOptionsCalls, 1);
    expect(harness.fakeApi.passkeySessionCalls, 1);
    expect(harness.fakePasskeys.assertionCalls, 1);
    expect(harness.fakeSession.signedIn, hasLength(1));
    expect(harness.currentLocation(tester), '/home');
  });

  testWidgets('submitting locks the fields and shows progress', (tester) async {
    final harness = OnboardingHarness();
    harness.fakeApi.registerGate = Completer<Session>();
    await pumpCreate(tester, harness);
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'ama@example.com');
    await tester.pump();
    await tester.tap(find.widgetWithText(FilledButton, 'Create account'));
    await tester.pump();

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(
      tester.widget<TextField>(find.byType(TextField).first).enabled,
      isFalse,
    );

    harness.fakeApi.registerGate!.complete(sessionFor(testUser()));
    await tester.pumpAndSettle();
  });

  testWidgets('offline disables account creation', (tester) async {
    final harness = OnboardingHarness(online: false);
    await pumpCreate(tester, harness);
    await tester.pumpAndSettle();

    expect(
      find.text(
        'Signing in, creating an account, and saving need a connection.',
      ),
      findsOneWidget,
    );
    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Create account'),
    );
    expect(button.onPressed, isNull);
  });
}
