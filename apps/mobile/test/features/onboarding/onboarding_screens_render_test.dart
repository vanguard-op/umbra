import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../core/support/fakes.dart';
import 'support/onboarding_fakes.dart';

void main() {
  const locations = [
    '/welcome',
    '/age',
    '/sign-up',
    '/onboarding/profile',
    '/onboarding/shadow',
  ];

  const sizes = [Size(390, 844), Size(900, 1000)];

  for (final size in sizes) {
    for (final dark in [false, true]) {
      testWidgets('all onboarding screens render at ${size.width.toInt()}px '
          'in ${dark ? 'dark' : 'light'} mode', (tester) async {
        for (final location in locations) {
          final harness = OnboardingHarness(
            size: size,
            dark: dark,
            session: FakeOnboardingSession(user: testUser()),
          );
          await harness.pump(tester, location);
          await pumpFrames(tester, 10);
          expect(
            tester.takeException(),
            isNull,
            reason: 'rendering $location failed',
          );
        }
      });
    }
  }
}
