import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:umbra/core/widgets/umbra_kit.dart';
import 'package:umbra/l10n/app_localizations.dart';

import 'support/onboarding_fakes.dart';
import 'support/test_fonts.dart';

/// Screen 3 states the age check gates the Create account action. The
/// validation notice therefore has to stay readable beside that action at the
/// mobile reference size instead of slipping behind it (Screen 3 States,
/// Screen 3 Visual Focus).
void main() {
  setUpAll(loadUmbraFonts);

  const tabletViewport = Size(900, 1000);

  Future<AppLocalizations> pumpCreateAccount(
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
    await harness.pump(tester, '/sign-up');
    await pumpFrames(tester, 12);
    return AppLocalizations.of(tester.element(find.byType(Scaffold).first));
  }

  void expectBannerReadable(WidgetTester tester, AppLocalizations l10n) {
    final screen = tester.getRect(find.byType(Scaffold).first);
    final message = tester.getRect(find.text(l10n.attestationRequiredNotice));
    final confirm = tester.getRect(find.text(l10n.attestationRequiredAction));
    final submit = tester.getRect(
      find.widgetWithText(UmbraButton, l10n.createAccountAction),
    );

    // Both banner lines stay inside the screen and above the submit action.
    for (final (label, rect) in [
      ('the age notice', message),
      ('the age check action', confirm),
    ]) {
      expect(
        rect.top,
        greaterThanOrEqualTo(screen.top),
        reason: '$label must not be pushed off the top edge',
      );
      expect(
        rect.bottom,
        lessThanOrEqualTo(screen.bottom),
        reason: '$label must not be pushed off the bottom edge',
      );
      expect(
        rect.bottom,
        lessThanOrEqualTo(submit.top),
        reason: '$label must not be covered by the submit action',
      );
    }
    expect(message.height, greaterThan(0));
  }

  testWidgets('the age notice sits above the submit action at 393x852', (
    tester,
  ) async {
    final l10n = await pumpCreateAccount(tester);

    expectBannerReadable(tester, l10n);
    expect(tester.takeException(), isNull);
  });

  testWidgets('the age notice stays readable in dark mode', (tester) async {
    final l10n = await pumpCreateAccount(tester, dark: true);

    expectBannerReadable(tester, l10n);
    expect(tester.takeException(), isNull);
  });

  testWidgets('the age notice stays readable at the largest text scale', (
    tester,
  ) async {
    final l10n = await pumpCreateAccount(tester, textScale: 2);

    expectBannerReadable(tester, l10n);
    expect(tester.takeException(), isNull);
  });

  testWidgets('the age notice stays readable on the tablet class', (
    tester,
  ) async {
    final l10n = await pumpCreateAccount(tester, size: tabletViewport);

    expectBannerReadable(tester, l10n);
    expect(tester.takeException(), isNull);
  });

  testWidgets('the tablet composition survives the largest text scale', (
    tester,
  ) async {
    final l10n = await pumpCreateAccount(
      tester,
      size: tabletViewport,
      textScale: 2,
    );

    expectBannerReadable(tester, l10n);
    expect(tester.takeException(), isNull);
  });
}
