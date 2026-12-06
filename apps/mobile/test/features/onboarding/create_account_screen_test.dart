import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/features/onboarding/controllers/onboarding_draft_controller.dart';

import '../../core/support/fakes.dart';
import 'support/onboarding_fakes.dart';

void main() {
  FilledButton primaryButton(WidgetTester tester, String label) {
    return tester.widget<FilledButton>(
      find.ancestor(of: find.text(label), matching: find.byType(FilledButton)),
    );
  }

  Future<void> enterEmail(WidgetTester tester, String email) async {
    await tester.enterText(find.byType(TextField).first, email);
    await pumpFrames(tester);
  }

  testWidgets('empty state disables the single Create action', (tester) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/sign-up');
    await pumpFrames(tester);

    expect(find.text('Create your account'), findsOneWidget);
    expect(primaryButton(tester, 'Create account').onPressed, isNull);
    expect(find.text('Enter a valid email address.'), findsNothing);
  });

  testWidgets('a valid address with an attestation creates the account', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    final container = await harness.pump(tester, '/sign-up');
    container
        .read(onboardingDraftProvider.notifier)
        .setAttestationToken('attestation-1');
    await pumpFrames(tester);

    await enterEmail(tester, 'ama@example.com');
    await tester.tap(find.text('Create account'));
    await pumpFrames(tester, 12);

    expect(harness.fakeApi.registerCalls, 1);
    expect(harness.fakeApi.lastEmail, 'ama@example.com');
    expect(harness.currentLocation(tester), '/onboarding/profile');
  });

  testWidgets('creating locks the fields and shows progress', (tester) async {
    final harness = OnboardingHarness();
    final container = await harness.pump(tester, '/sign-up');
    container
        .read(onboardingDraftProvider.notifier)
        .setAttestationToken('attestation-1');
    harness.fakeApi.registerGate = Completer<Session>();
    await pumpFrames(tester);

    await enterEmail(tester, 'ama@example.com');
    await tester.tap(find.text('Create account'));
    await pumpFrames(tester);

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(
      tester.widget<TextField>(find.byType(TextField).first).enabled,
      isFalse,
    );

    harness.fakeApi.registerGate!.complete(sessionFor(testUser()));
    await pumpFrames(tester, 12);

    expect(harness.currentLocation(tester), '/onboarding/profile');
  });

  testWidgets('an invalid address keeps the action disabled and names it', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/sign-up');
    await pumpFrames(tester);

    await enterEmail(tester, 'ama@');

    expect(find.text('Enter a valid email address.'), findsOneWidget);
    expect(primaryButton(tester, 'Create account').onPressed, isNull);
  });

  testWidgets('a duplicate address resumes sign-in and keeps the value', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    final container = await harness.pump(tester, '/sign-up');
    container
        .read(onboardingDraftProvider.notifier)
        .setAttestationToken('attestation-1');
    harness.fakeApi.registerError = const ApiException(
      ConflictFailure(detail: 'The email exists.'),
    );
    await pumpFrames(tester);

    await enterEmail(tester, 'ama@example.com');
    await tester.tap(find.text('Create account'));
    await pumpFrames(tester, 12);

    expect(
      find.text('That email already has an account. Sign in instead.'),
      findsOneWidget,
    );
    expect(find.text('Welcome back'), findsWidgets);
    expect(find.text('ama@example.com'), findsOneWidget);
  });

  testWidgets('an unavailable passkey falls back to the email code', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    final container = await harness.pump(tester, '/sign-up');
    container
        .read(onboardingDraftProvider.notifier)
        .setAttestationToken('attestation-1');
    harness.fakePasskeys.unavailable = true;
    await pumpFrames(tester);

    await enterEmail(tester, 'ama@example.com');
    await tester.tap(find.text('Create account'));
    await pumpFrames(tester, 12);

    expect(
      find.text(
        "Passkeys aren't available on this device. "
        "We'll use an email code instead.",
      ),
      findsOneWidget,
    );
    expect(harness.fakeApi.sendCodeCalls, 1);
    expect(find.text('One-time code'), findsOneWidget);
    expect(find.text('We sent a code to ama@example.com.'), findsOneWidget);
  });

  testWidgets('the email code path verifies a one-time code', (tester) async {
    final harness = OnboardingHarness();
    final container = await harness.pump(tester, '/sign-up');
    container
        .read(onboardingDraftProvider.notifier)
        .setAttestationToken('attestation-1');
    await pumpFrames(tester);

    await enterEmail(tester, 'ama@example.com');
    await tester.tap(find.text('Use an email code instead'));
    await pumpFrames(tester);

    expect(find.text('Email me a code'), findsOneWidget);
    await tester.tap(find.text('Email me a code'));
    await pumpFrames(tester, 12);

    await tester.enterText(find.byType(TextField).at(1), '123456');
    await pumpFrames(tester);
    await tester.tap(find.text('Use this code'));
    await pumpFrames(tester, 12);

    expect(harness.fakeApi.emailCodeSessionCalls, 1);
    expect(harness.currentLocation(tester), '/onboarding/profile');
  });

  testWidgets('a missing attestation blocks creation and offers the gate', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/sign-up');
    await pumpFrames(tester);

    await enterEmail(tester, 'ama@example.com');

    expect(
      find.text('Confirm your age before creating an account.'),
      findsOneWidget,
    );
    expect(primaryButton(tester, 'Create account').onPressed, isNull);

    await tester.tap(find.text('Confirm my age'));
    await pumpFrames(tester);

    expect(harness.currentLocation(tester), '/age');
  });

  testWidgets('a failed registration shows an inline retry', (tester) async {
    final harness = OnboardingHarness();
    final container = await harness.pump(tester, '/sign-up');
    container
        .read(onboardingDraftProvider.notifier)
        .setAttestationToken('attestation-1');
    harness.fakeApi.registrationOptionsError = const ApiException(
      NetworkFailure(),
    );
    await pumpFrames(tester);

    await enterEmail(tester, 'ama@example.com');
    await tester.tap(find.text('Create account'));
    await pumpFrames(tester, 12);

    expect(
      find.text('Something went wrong. Check your connection and try again.'),
      findsOneWidget,
    );

    await tester.ensureVisible(find.text('Try again'));
    await pumpFrames(tester);
    await tester.tap(find.text('Try again'));
    await pumpFrames(tester, 12);

    expect(harness.fakeApi.registrationOptionsCalls, 2);
  });

  testWidgets('offline locks the primary action', (tester) async {
    final harness = OnboardingHarness(online: false);
    final container = await harness.pump(tester, '/sign-up');
    container
        .read(onboardingDraftProvider.notifier)
        .setAttestationToken('attestation-1');
    await pumpFrames(tester);

    await enterEmail(tester, 'ama@example.com');

    expect(
      find.text(
        'Signing in, creating an account, and saving need a connection.',
      ),
      findsOneWidget,
    );
    expect(primaryButton(tester, 'Create account').onPressed, isNull);
  });

  testWidgets('sign-in mode starts from the existing-account heading', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/sign-up?mode=sign-in');
    await pumpFrames(tester);

    expect(find.text('Welcome back'), findsWidgets);
    expect(find.text('Sign in'), findsWidgets);
  });
}
