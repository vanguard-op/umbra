import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/api/api_failure.dart';
import 'package:umbra/core/api/api_models.dart';
import 'package:umbra/features/onboarding/data/photo_picker.dart';

import '../../core/support/fakes.dart';
import 'support/onboarding_fakes.dart';

void main() {
  OnboardingHarness harnessForProfile({
    bool online = true,
    String? deviceZone = 'Europe/Berlin',
    User? user,
  }) {
    return OnboardingHarness(
      session: FakeOnboardingSession(user: user ?? testUser()),
      online: online,
      timeZone: FakeTimeZoneService()..deviceZone = deviceZone,
    );
  }

  Future<void> tapSave(WidgetTester tester) async {
    final finder = find.widgetWithText(FilledButton, 'Save and continue');
    await tester.ensureVisible(finder);
    await tester.pump();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  testWidgets(
    'Profile Setup shows the name, photo empty state, and time zone',
    (tester) async {
      final harness = harnessForProfile();
      await harness.pump(tester, '/onboarding/profile');
      await tester.pumpAndSettle();

      expect(find.text('How friends will see you.'), findsOneWidget);
      expect(find.text('Add a photo'), findsOneWidget);
      expect(
        find.text('JPEG, PNG, or WebP up to 5 MB. You can add one later.'),
        findsOneWidget,
      );
      expect(find.text('Europe/Berlin'), findsOneWidget);
      expect(
        tester.widget<TextField>(find.byType(TextField).first).controller!.text,
        'Ama Mensah',
      );
    },
  );

  testWidgets('an empty name shows the validation and disables save', (
    tester,
  ) async {
    final harness = harnessForProfile();
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, '');
    await tester.pump();

    expect(find.text('Enter the name friends will see.'), findsOneWidget);
    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Save and continue'),
    );
    expect(button.onPressed, isNull);
  });

  testWidgets('a name over 80 characters shows the count and disables save', (
    tester,
  ) async {
    final harness = harnessForProfile();
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'a' * 81);
    await tester.pump();

    expect(find.text('81/80'), findsOneWidget);
    expect(
      find.text('Keep your name to 80 characters or fewer.'),
      findsOneWidget,
    );
    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Save and continue'),
    );
    expect(button.onPressed, isNull);
  });

  testWidgets('choosing a photo shows the preview', (tester) async {
    final harness = harnessForProfile();
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(OutlinedButton, 'Add a photo'));
    await tester.pumpAndSettle();

    expect(find.text('Change photo'), findsOneWidget);
    expect(find.byType(Image), findsOneWidget);
    expect(harness.fakePhotoPicker.pickCalls, 1);
  });

  testWidgets('an unsupported photo keeps the rest editable', (tester) async {
    final harness = harnessForProfile();
    harness.fakePhotoPicker.error = const PhotoUnsupportedType('photo.gif');
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(OutlinedButton, 'Add a photo'));
    await tester.pumpAndSettle();

    expect(
      find.text(
        "That file type isn't supported. Use a JPEG, PNG, or WebP under 5 MB.",
      ),
      findsOneWidget,
    );
    expect(find.text('Try again'), findsOneWidget);
    expect(
      tester.widget<TextField>(find.byType(TextField).first).controller!.text,
      'Ama Mensah',
    );
  });

  testWidgets('saving keeps the name and locale and records the time zone', (
    tester,
  ) async {
    final harness = harnessForProfile();
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    await tester.enterText(find.byType(TextField).first, 'Ama M.');
    await tapSave(tester);

    expect(harness.fakeApi.updateProfileCalls, 1);
    expect(harness.fakeApi.lastDisplayName, 'Ama M.');
    expect(harness.fakeApi.lastLocale, 'en-US');
    expect(harness.fakeApi.lastTimeZone, 'Europe/Berlin');
    expect(harness.fakeDraftStore.writes, 1);
    expect(harness.fakeDraftStore.timeZone, 'Europe/Berlin');
    expect(harness.currentLocation(tester), '/onboarding/shadow');
  });

  testWidgets('the server-recorded time zone is shown on return', (
    tester,
  ) async {
    final harness = harnessForProfile(
      user: testUser(timeZone: 'America/New_York'),
    );
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    expect(find.text('America/New_York'), findsOneWidget);
  });

  testWidgets('a device without a time zone defaults to UTC and saves it', (
    tester,
  ) async {
    final harness = harnessForProfile(deviceZone: null);
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    expect(find.text('UTC'), findsOneWidget);
    await tapSave(tester);

    expect(harness.fakeApi.lastTimeZone, 'Etc/UTC');
  });

  testWidgets('a photo upload failure keeps the values and allows saving', (
    tester,
  ) async {
    final harness = harnessForProfile();
    harness.fakeApi.uploadPhotoError = const ApiException(
      ServerFailure(detail: 'The upload failed.'),
    );
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    await tester.tap(find.widgetWithText(OutlinedButton, 'Add a photo'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField).first, 'Ama M.');
    await tapSave(tester);

    expect(
      find.text('Your photo didn\'t upload. Try again, or save without it.'),
      findsOneWidget,
    );
    expect(
      tester.widget<TextField>(find.byType(TextField).first).controller!.text,
      'Ama M.',
    );

    final saveWithout = find.widgetWithText(TextButton, 'Save without a photo');
    await tester.ensureVisible(saveWithout);
    await tester.pump();
    await tester.tap(saveWithout);
    await tester.pumpAndSettle();

    expect(harness.fakeApi.updateProfileCalls, 1);
    expect(harness.currentLocation(tester), '/onboarding/shadow');
  });

  testWidgets('a save failure shows retry and keeps the entries', (
    tester,
  ) async {
    final harness = harnessForProfile();
    harness.fakeApi.updateProfileError = const ApiException(
      ServerFailure(detail: 'The profile could not be saved.'),
    );
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    await tapSave(tester);

    expect(find.text('The profile could not be saved.'), findsOneWidget);
    expect(find.text('Try again'), findsOneWidget);
    expect(
      tester.widget<TextField>(find.byType(TextField).first).controller!.text,
      'Ama Mensah',
    );
  });

  testWidgets('the time zone picker filters and selects an IANA zone', (
    tester,
  ) async {
    final harness = harnessForProfile();
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    await tester.ensureVisible(find.text('Europe/Berlin'));
    await tester.pump();
    await tester.tap(find.text('Europe/Berlin'));
    await tester.pumpAndSettle();

    expect(find.text('Choose a time zone'), findsOneWidget);
    await tester.enterText(find.byType(TextField).last, 'New York');
    await tester.pumpAndSettle();
    await tester.tap(find.text('America/New_York'));
    await tester.pumpAndSettle();

    expect(find.text('America/New_York'), findsOneWidget);
  });

  testWidgets('offline shows the notice and disables save', (tester) async {
    final harness = harnessForProfile(online: false);
    await harness.pump(tester, '/onboarding/profile');
    await tester.pumpAndSettle();

    expect(
      find.text(
        'Signing in, creating an account, and saving need a connection.',
      ),
      findsOneWidget,
    );
    final button = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Save and continue'),
    );
    expect(button.onPressed, isNull);
  });
}
