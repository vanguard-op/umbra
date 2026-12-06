import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/onboarding_fakes.dart';

/// Flow 1: a visitor moves from Welcome through the age gate, account
/// creation, profile setup, and shadow introduction to Home (FEAT-001,
/// FEAT-013, Flow 1).
void main() {
  testWidgets('the onboarding flow reaches Home end to end', (tester) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/welcome');
    await pumpFrames(tester);

    await tester.tap(find.text('Create account'));
    await pumpFrames(tester);
    expect(harness.currentLocation(tester), '/age');

    await tester.tap(find.byType(Checkbox));
    await pumpFrames(tester);
    await tester.tap(find.text('Confirm and continue'));
    await pumpFrames(tester, 12);
    expect(harness.currentLocation(tester), '/sign-up');

    await tester.enterText(find.byType(TextField).first, 'ama@example.com');
    await pumpFrames(tester);
    await tester.tap(find.text('Create account'));
    await pumpFrames(tester, 12);
    expect(harness.currentLocation(tester), '/onboarding/profile');

    await pumpFrames(tester, 12);
    await tester.tap(find.text('Save and continue'));
    await pumpFrames(tester, 12);
    expect(harness.currentLocation(tester), '/onboarding/shadow');

    await pumpFrames(tester, 12);
    await tester.enterText(find.byType(TextField).first, 'Sable');
    await pumpFrames(tester);
    await tester.tap(find.text('Finish setup'));
    await pumpFrames(tester, 12);

    expect(harness.currentLocation(tester), '/home');
    expect(harness.fakeApi.attestCalls, 1);
    expect(harness.fakeApi.registerCalls, 1);
    expect(harness.fakeApi.updateProfileCalls, 1);
    expect(harness.fakeApi.updateShadowCalls, 1);
    expect(harness.fakeApi.lastShadowName, 'Sable');
  });
}
