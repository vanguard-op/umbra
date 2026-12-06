import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/onboarding_fakes.dart';
import 'support/test_fonts.dart';

/// Screen 5 declares the shadow preview beside the tone choice as its visual
/// focus. At the mobile reference size both must own the first view rather
/// than falling below the fold (Screen 5 Visual Focus, Screen 5 Design note).
void main() {
  setUpAll(loadUmbraFonts);

  const previewSample =
      "I can make that work. I'll check the details with you first.";

  Future<void> pumpShadow(
    WidgetTester tester, {
    Size size = mobileFocusViewport,
    bool dark = false,
    double textScale = 1,
  }) async {
    final harness = OnboardingHarness(
      size: size,
      dark: dark,
      textScale: textScale,
      safeArea: size == mobileFocusViewport
          ? mobileFocusSafeArea
          : EdgeInsets.zero,
    );
    await harness.pump(tester, '/onboarding/shadow');
    await pumpFrames(tester, 12);
  }

  testWidgets('the voice choice and preview own the first view at 393x852', (
    tester,
  ) async {
    await pumpShadow(tester);

    final viewport = tester.getRect(find.byType(SingleChildScrollView).first);
    final voice = tester.getRect(find.text('Voice'));
    final preview = tester.getRect(find.text('Preview'));
    final sample = tester.getRect(find.text(previewSample));
    final tones = [
      tester.getRect(find.text('Plain')),
      tester.getRect(find.text('Warm')),
      tester.getRect(find.text('Formal')),
    ];

    for (final rect in [voice, preview, sample, ...tones]) {
      expect(rect.top, greaterThanOrEqualTo(viewport.top));
      expect(
        rect.bottom,
        lessThanOrEqualTo(viewport.bottom),
        reason: 'the declared focus must sit above the fold',
      );
    }

    // The pair reads side by side, as the screen declares.
    expect(voice.left, lessThan(preview.left));
    expect((voice.top - preview.top).abs(), lessThan(50));
  });

  testWidgets('the focus keeps its place in dark mode', (tester) async {
    await pumpShadow(tester, dark: true);

    final viewport = tester.getRect(find.byType(SingleChildScrollView).first);
    expect(
      tester.getRect(find.text(previewSample)).bottom,
      lessThanOrEqualTo(viewport.bottom),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('the composition survives the largest text scale on mobile', (
    tester,
  ) async {
    await pumpShadow(tester, textScale: 2);

    expect(tester.takeException(), isNull);
    expect(find.text('Voice'), findsOneWidget);
    expect(find.text('Preview'), findsOneWidget);
  });

  testWidgets('the composition survives the largest text scale on tablet', (
    tester,
  ) async {
    await pumpShadow(tester, size: const Size(900, 1000), textScale: 2);

    expect(tester.takeException(), isNull);
    expect(find.text('Voice'), findsOneWidget);
    expect(find.text('Preview'), findsOneWidget);
  });
}
