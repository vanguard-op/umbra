import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/features/onboarding/data/onboarding_models.dart';

import 'support/onboarding_fakes.dart';

void main() {
  Future<void> checkAdult(WidgetTester tester) async {
    await tester.tap(find.byType(Checkbox));
    await pumpFrames(tester);
  }

  testWidgets('empty state keeps Continue disabled until confirmed', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/age');
    await pumpFrames(tester);

    expect(find.text('A quick check before you start.'), findsOneWidget);
    expect(
      tester.widget<FilledButton>(find.byType(FilledButton)).onPressed,
      isNull,
    );

    await checkAdult(tester);

    expect(
      tester.widget<FilledButton>(find.byType(FilledButton)).onPressed,
      isNotNull,
    );
  });

  testWidgets('confirming records the attestation and opens sign-up', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/age');
    await pumpFrames(tester);

    await checkAdult(tester);
    await tester.tap(find.text('Confirm and continue'));
    await pumpFrames(tester);

    expect(harness.fakeApi.attestCalls, 1);
    expect(harness.currentLocation(tester), '/sign-up');
  });

  testWidgets('submitting shows progress on the primary action', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    harness.fakeApi.ageGate = Completer<AgeAttestation>();
    await harness.pump(tester, '/age');
    await pumpFrames(tester);

    await checkAdult(tester);
    await tester.tap(find.text('Confirm and continue'));
    await pumpFrames(tester);

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(
      tester.widget<FilledButton>(find.byType(FilledButton)).onPressed,
      isNull,
    );

    harness.fakeApi.ageGate!.complete(testAttestation);
    await pumpFrames(tester, 12);

    expect(harness.currentLocation(tester), '/sign-up');
  });

  testWidgets('pending account names the blocked actions', (tester) async {
    final pendingUser = User(
      id: 'user-1',
      displayName: 'Ama Mensah',
      email: 'ama@example.com',
      locale: 'en-US',
      role: 'user',
      status: 'pending',
      createdAt: DateTime.utc(2027, 1, 10, 9),
    );
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: pendingUser),
    );
    await harness.pump(tester, '/age');
    await pumpFrames(tester);

    expect(find.text('Finish activating your account.'), findsOneWidget);
    expect(
      find.text(
        "Until you confirm your age, your shadow can't message friends, "
        'accept invites, or act for you.',
      ),
      findsOneWidget,
    );
    expect(find.text('Confirm my age'), findsOneWidget);
  });

  testWidgets('under age shows the age floor with no way forward', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/age');
    await pumpFrames(tester);

    await tester.tap(find.text("I'm not 18 yet"));
    await pumpFrames(tester);

    expect(find.text('Umbra is for adults.'), findsOneWidget);
    expect(find.byType(Checkbox), findsNothing);

    await tester.tap(find.text('Back to Welcome'));
    await pumpFrames(tester);

    expect(harness.currentLocation(tester), '/welcome');
  });

  testWidgets('a failed attestation shows an inline retry', (tester) async {
    final harness = OnboardingHarness();
    harness.fakeApi.ageError = const ApiException(NetworkFailure());
    await harness.pump(tester, '/age');
    await pumpFrames(tester);

    await checkAdult(tester);
    await tester.tap(find.text('Confirm and continue'));
    await pumpFrames(tester);

    expect(
      find.text('Something went wrong. Check your connection and try again.'),
      findsOneWidget,
    );

    await tester.ensureVisible(find.text('Try again'));
    await pumpFrames(tester);
    await tester.tap(find.text('Try again'));
    await pumpFrames(tester);

    expect(harness.fakeApi.attestCalls, 2);
  });

  testWidgets('offline disables the confirmation action', (tester) async {
    final harness = OnboardingHarness(online: false);
    await harness.pump(tester, '/age');
    await pumpFrames(tester);

    await checkAdult(tester);

    expect(
      find.text(
        'Signing in, creating an account, and saving need a connection.',
      ),
      findsOneWidget,
    );
    expect(
      tester.widget<FilledButton>(find.byType(FilledButton)).onPressed,
      isNull,
    );
  });
}
