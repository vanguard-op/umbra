import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';

import 'support/onboarding_fakes.dart';

void main() {
  testWidgets('default shows the mark, promise, and both entry actions', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/welcome');
    await pumpFrames(tester);

    expect(find.byType(UmbraBrandMark), findsOneWidget);
    expect(find.text('Your shadow, in the room.'), findsOneWidget);
    expect(find.text('Create account'), findsOneWidget);
    expect(find.text('Sign in'), findsOneWidget);
    expect(
      find.text("Your shadow can't contact anyone until they agree to it."),
      findsOneWidget,
    );
  });

  testWidgets('Create account opens the age gate', (tester) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/welcome');
    await pumpFrames(tester);

    await tester.tap(find.text('Create account'));
    await pumpFrames(tester);

    expect(harness.currentLocation(tester), '/age');
  });

  testWidgets('Sign in opens the sign-up screen in sign-in mode', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/welcome');
    await pumpFrames(tester);

    await tester.tap(find.text('Sign in'));
    await pumpFrames(tester);

    expect(harness.currentLocation(tester), contains('/sign-up?mode=sign-in'));
  });

  testWidgets('offline shows the connection notice', (tester) async {
    final harness = OnboardingHarness(online: false);
    await harness.pump(tester, '/welcome');
    await pumpFrames(tester);

    expect(
      find.text(
        'Signing in, creating an account, and saving need a connection.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('an unresolved return path shows the inline error', (
    tester,
  ) async {
    final harness = OnboardingHarness();
    await harness.pump(tester, '/welcome?from=https%3A%2F%2Fevil.example');
    await pumpFrames(tester);

    expect(find.text("That link didn't lead anywhere."), findsOneWidget);

    await tester.ensureVisible(find.text('Start again'));
    await pumpFrames(tester);
    await tester.tap(find.text('Start again'));
    await pumpFrames(tester);

    expect(harness.currentLocation(tester), '/welcome');
  });
}
