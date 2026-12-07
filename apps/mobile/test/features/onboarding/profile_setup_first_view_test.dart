import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/onboarding_fakes.dart';
import 'support/test_fonts.dart';

/// Screen 4 keeps the time zone select and its helper in the reading column
/// while the primary action stays pinned below it. At the mobile reference
/// size the pinned action must not sit over either line (Screen 4 Components,
/// Screen 4 States).
void main() {
  setUpAll(loadUmbraFonts);

  const tabletViewport = Size(900, 1000);

  Future<AppLocalizations> pumpProfile(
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
    await harness.pump(tester, '/onboarding/profile');
    await pumpFrames(tester, 12);
    return AppLocalizations.of(tester.element(find.byType(Scaffold).first));
  }

  void expectClearOfAction(
    WidgetTester tester,
    AppLocalizations l10n,
    String label,
    Finder finder,
  ) {
    final save = tester.getRect(
      find.widgetWithText(UmbraButton, l10n.profileContinue),
    );
    final scroll = tester.getRect(find.byType(SingleChildScrollView).first);
    final rect = tester.getRect(finder.first);

    expect(
      rect.bottom,
      lessThanOrEqualTo(scroll.bottom),
      reason: '$label must stay in the reading column above the action',
    );
    expect(
      rect.bottom,
      lessThanOrEqualTo(save.top),
      reason: '$label must not be covered by Save and continue',
    );
  }

  testWidgets('the time zone row clears the action at 393x852', (tester) async {
    final l10n = await pumpProfile(tester);

    expectClearOfAction(
      tester,
      l10n,
      'the time zone label',
      find.text(l10n.timeZoneLabel),
    );
    expectClearOfAction(
      tester,
      l10n,
      'the time zone helper',
      find.text(l10n.timeZoneHint),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('the time zone row clears the action in dark mode', (
    tester,
  ) async {
    final l10n = await pumpProfile(tester, dark: true);

    expectClearOfAction(
      tester,
      l10n,
      'the time zone helper',
      find.text(l10n.timeZoneHint),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('the time zone row clears the action on the tablet class', (
    tester,
  ) async {
    final l10n = await pumpProfile(tester, size: tabletViewport);

    expectClearOfAction(
      tester,
      l10n,
      'the time zone helper',
      find.text(l10n.timeZoneHint),
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('the composition survives the largest text scale', (
    tester,
  ) async {
    final l10n = await pumpProfile(tester, textScale: 2);

    expect(tester.takeException(), isNull);
    expect(find.text(l10n.displayNameLabel), findsOneWidget);
    expect(
      find.widgetWithText(UmbraButton, l10n.profileContinue),
      findsOneWidget,
    );

    // The column scrolls rather than clips when the text grows.
    await tester.drag(
      find.byType(SingleChildScrollView).first,
      const Offset(0, -900),
    );
    await tester.pump();
    expect(find.text(l10n.timeZoneHint), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
