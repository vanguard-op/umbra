import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/features/onboarding/data/photo_picker.dart';

import '../../core/support/fakes.dart';
import 'support/onboarding_fakes.dart';

void main() {
  FilledButton primaryButton(WidgetTester tester, String label) {
    return tester.widget<FilledButton>(
      find.ancestor(of: find.text(label), matching: find.byType(FilledButton)),
    );
  }

  Future<void> selectPhoto(WidgetTester tester) async {
    await tester.tap(find.text('Add a photo'));
    await pumpFrames(tester, 12);
  }

  testWidgets('defaults load the saved name, locale, and time zone', (
    tester,
  ) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    expect(find.text('How friends will see you.'), findsOneWidget);
    expect(find.text('Ama Mensah'), findsOneWidget);
    expect(find.text('Europe/Berlin'), findsOneWidget);
    expect(primaryButton(tester, 'Save and continue').onPressed, isNotNull);
  });

  testWidgets('saving the profile opens the shadow introduction', (
    tester,
  ) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    await tester.tap(find.text('Save and continue'));
    await pumpFrames(tester, 12);

    expect(harness.fakeApi.updateProfileCalls, 1);
    expect(harness.fakeApi.lastDisplayName, 'Ama Mensah');
    expect(harness.currentLocation(tester), '/onboarding/shadow');
  });

  testWidgets('saving shows progress on the primary action', (tester) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    harness.fakeApi.updateProfileGate = Completer<User>();
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    await tester.tap(find.text('Save and continue'));
    await pumpFrames(tester);

    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(primaryButton(tester, 'Saving…').onPressed, isNull);

    harness.fakeApi.updateProfileGate!.complete(testUser());
    await pumpFrames(tester, 12);

    expect(harness.currentLocation(tester), '/onboarding/shadow');
  });

  testWidgets('an empty name disables saving', (tester) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    await tester.enterText(find.byType(TextField).first, '');
    await pumpFrames(tester);

    expect(find.text('Enter the name friends will see.'), findsOneWidget);
    expect(primaryButton(tester, 'Save and continue').onPressed, isNull);
  });

  testWidgets('a name over the limit shows the count and disables saving', (
    tester,
  ) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    await tester.enterText(find.byType(TextField).first, 'a' * 81);
    await pumpFrames(tester);

    expect(
      find.text('Keep your name to 80 characters or fewer.'),
      findsOneWidget,
    );
    expect(find.text('81/80'), findsOneWidget);
    expect(primaryButton(tester, 'Save and continue').onPressed, isNull);
  });

  testWidgets('the empty photo state offers an add action', (tester) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    expect(
      find.text('JPEG, PNG, or WebP up to 5 MB. You can add one later.'),
      findsOneWidget,
    );

    await selectPhoto(tester);

    expect(find.text('Change photo'), findsOneWidget);
    expect(find.text('Remove photo'), findsOneWidget);
  });

  testWidgets('a rejected photo names the size limit', (tester) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    harness.fakePhotoPicker.error = const PhotoTooLarge(6 * 1024 * 1024);
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    await selectPhoto(tester);

    expect(
      find.text('That photo is larger than 5 MB. Choose a smaller one.'),
      findsOneWidget,
    );
  });

  testWidgets('a failed save keeps the values and retries', (tester) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    harness.fakeApi.updateProfileError = const ApiException(NetworkFailure());
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    await tester.tap(find.text('Save and continue'));
    await pumpFrames(tester, 12);

    expect(
      find.text(
        "We couldn't save your profile. Your entries are safe. Try again.",
      ),
      findsOneWidget,
    );
    expect(find.text('Ama Mensah'), findsOneWidget);

    await tester.ensureVisible(find.text('Try again'));
    await pumpFrames(tester);
    await tester.tap(find.text('Try again'));
    await pumpFrames(tester, 12);

    expect(harness.fakeApi.updateProfileCalls, 2);
  });

  testWidgets('a failed photo upload can complete without the photo', (
    tester,
  ) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    harness.fakeApi.uploadPhotoError = const ApiException(NetworkFailure());
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    await selectPhoto(tester);
    await tester.tap(find.text('Save and continue'));
    await pumpFrames(tester, 12);

    expect(
      find.text("Your photo didn't upload. Try again, or save without it."),
      findsOneWidget,
    );

    await tester.ensureVisible(find.text('Save without a photo'));
    await pumpFrames(tester);
    await tester.tap(find.text('Save without a photo'));
    await pumpFrames(tester, 12);

    expect(harness.fakeApi.updateProfileCalls, 1);
    expect(harness.currentLocation(tester), '/onboarding/shadow');
  });

  testWidgets('a missing device zone preselects UTC and says so', (
    tester,
  ) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    harness.fakeTimeZone.deviceZone = null;
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    expect(find.text('UTC'), findsOneWidget);
    expect(
      find.text(
        "We couldn't read your device's time zone, so we chose UTC. "
        'You can change it.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('the time zone picker changes the selection', (tester) async {
    final harness = OnboardingHarness(
      session: FakeOnboardingSession(user: testUser()),
    );
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    await tester.ensureVisible(find.text('Europe/Berlin'));
    await pumpFrames(tester);
    await tester.tap(find.text('Europe/Berlin'));
    await pumpFrames(tester);

    expect(find.text('Choose a time zone'), findsOneWidget);

    await tester.enterText(find.byType(TextField).last, 'New_York');
    await pumpFrames(tester);
    await tester.ensureVisible(find.text('America/New_York'));
    await pumpFrames(tester);
    await tester.tap(find.text('America/New_York'));
    await pumpFrames(tester, 12);

    expect(find.text('America/New_York'), findsOneWidget);
  });

  testWidgets('offline disables saving', (tester) async {
    final harness = OnboardingHarness(
      online: false,
      session: FakeOnboardingSession(user: testUser()),
    );
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);

    expect(primaryButton(tester, 'Save and continue').onPressed, isNull);
  });
}
